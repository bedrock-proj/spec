// Event entry and the return from an event, as the Privileged Execution and Events chapters give.

// Shutdown: the logical processor executes no instruction until a platform reset.
register shutdown : bool

// The halted state: the logical processor fetches no instruction until an event enters (U-274).
register halted : bool = false

$[sail_helper "Events"]
val enter_halted_state : unit -> unit
function enter_halted_state() = halted = true

// The stack pair that a user-origin entry loads.
enum event_stack = {EVENT_STACK_SYSTEM_CALL, EVENT_STACK_INTERRUPT, EVENT_STACK_FAULT}

// What an entry delivers. failure is true for a delivery-failure event, exception for an event of the exception
// class, and trigger for an event of a trigger slot, whose entry saves STATUS.RF as 1 (the Single Step and the Resume
// Flag section of the Debug Events and Triggers chapter).
struct delivery = {
  code : bits(32),
  frame : frame_type,
  stack : event_stack,
  nmi : bool,
  exception : bool,
  failure : bool,
  trigger : bool,
  saved_pc : bits(64),
  payload : FRAME_payload,
}

// The addresses that give the saved PC of an exception: the instruction that caused it, the instruction that follows
// it, and the saved PC that the source of the event gives in its error code.
struct exception_addresses = {
  instruction : bits(64),
  following : bits(64),
  source : bits(64),
}

val exception_delivery : (event, exception_addresses, FRAME_payload) -> delivery
function exception_delivery(raised, addresses, payload) = {
  let saved : bits(64) = match event_saved_pc(raised) {
    SAVED_PC_INSTRUCTION => addresses.instruction,
    SAVED_PC_FOLLOWING => addresses.following,
    SAVED_PC_ERROR_CODE => addresses.source,
    SAVED_PC_FAILED_DELIVERY => {
      assert(false, "deliver gives a delivery-failure event the saved PC of the failed delivery");
      addresses.instruction
    },
  };
  struct {
    code = event_code(raised),
    frame = event_frame_type(raised),
    stack = if raised == SYSTEM_CALL then EVENT_STACK_SYSTEM_CALL else EVENT_STACK_FAULT,
    nmi = false,
    exception = true,
    failure = false,
    trigger = false,
    saved_pc = saved,
    payload = payload,
  }
}

// A maskable interrupt of the identity, or an NMI with the selector from its source. The saved PC is the address of
// the next instruction that the interrupted context executes.
val source_delivery : (event_class, bits(24), bits(64)) -> delivery
function source_delivery(source, selector, next) = struct {
  code = class_event_code(source, selector),
  frame = class_frame_type(source),
  stack = if source == EVENT_CLASS_INTERRUPT then EVENT_STACK_INTERRUPT else EVENT_STACK_FAULT,
  nmi = source == EVENT_CLASS_NMI,
  exception = false,
  failure = false,
  trigger = false,
  saved_pc = next,
  payload = no_payload,
}

val slot_count : list(bits(64)) -> int
function slot_count(slots) = match slots {
  _ :: rest => 1 + slot_count(rest),
  [||] => 0,
}

val slots_append : (list(bits(64)), list(bits(64))) -> list(bits(64))
function slots_append(first, second) = match first {
  slot :: rest => slot :: slots_append(rest, second),
  [||] => second,
}

// The bytes of the slots, the first slot at the lowest address.
val slots_bits : forall 'n, 'n >= 0. (int('n), list(bits(64))) -> bits(64 * 'n)
function slots_bits(count, slots) = {
  var value : bits(64 * 'n) = sail_zeros(64 * count);
  var rest = slots;
  var index : int = 0;
  while not(is_empty(rest)) do {
    match rest {
      slot :: others => {
        value = set_slice_bits(64 * count, 64, value, 64 * index, slot);
        index = index + 1;
        rest = others
      },
      [||] => (),
    }
  };
  value
}

// The delivery-failure event of a failed check of an entry, with the addresses of the failed frame access that the
// check produced, as the description of the delivery failure error code gives.
struct entry_failure = {
  stage : event,
  fault_ea : option(bits(64)),
  fault_linear : option(bits(64)),
}

val failed_stage : event -> option(entry_failure)
function failed_stage(stage) = Some(struct {stage = stage, fault_ea = None(), fault_linear = None()})

// A failed check of the frame access, with the addresses of the page payload of its event.
val failed_frame : FRAME_payload -> option(entry_failure)
function failed_frame(payload) = {
  let code = Mk_PAGE_ERROR_CODE(payload.ERROR_CODE);
  Some(struct {
    stage = EVENT_FRAME_ADDRESS_FAILURE,
    fault_ea = if code[FAULT_EA_VALID] == 0b1 then Some(payload.FAULT_EA) else None(),
    fault_linear = if code[FAULT_LINEAR_VALID] == 0b1 then Some(payload.FAULT_LINEAR) else None(),
  })
}

// One entry: the checks in the order of the Event Entry section, then the store and the changes as one transition.
// The result is the failure of a failed check, or None when the entry commits.
val enter : delivery -> option(entry_failure)
function enter(event_delivery) = {
  let d = event_delivery;
  let user_origin = STATUS[EA] == 0b0 & STATUS[PM] == 0b0;
  if not(valid_entry_address(EPC) & valid_segment(ECS) & valid_segment(EDS) & valid_segment(EXS)) then return failed_stage(EVENT_ENTRY_STATE_FAILURE);
  let (stack_segment, top) : (register(SEGMENT_value), bits(64)) =
    if d.failure & DFA == 0b0 then (ref DSS, DSP)
    else if user_origin then match d.stack {
      EVENT_STACK_SYSTEM_CALL => (ref SSS, SSP),
      EVENT_STACK_INTERRUPT => (ref ISS, ISP),
      EVENT_STACK_FAULT => (ref FSS, FSP),
    }
    else (ref SS, SP);
  if not(valid_segment(*stack_segment)) then return failed_stage(EVENT_STACK_STATE_FAILURE);
  let saved_status = if d.trigger then [STATUS with RF = 0b1] else STATUS;
  let header : FRAME = struct {
    FRAME_CONTROL = event_frame_control([
      Mk_FRAME_FRAME_CONTROL(sail_zeros(64)) with
        STATUS = saved_status.bits,
        FLAGS = FLAGS.bits,
        SAVED_DFA = DFA,
        FRAME_TYPE = frame_type_code(d.frame),
        FRAME_SIZE = frame_type_size(d.frame)
    ].bits),
    EVENT_INFO = sail_zero_extend(d.code, 64),
    SAVED_PC = d.saved_pc,
    SAVED_SP = SP,
    SAVED_CS = CS.bits,
    SAVED_DS = DS.bits,
    SAVED_SS = SS.bits,
    SAVED_XS = XS.bits,
  };
  let payload = frame_type_payload(d.frame, d.payload);
  let slots = if user_origin then payload else slots_append(FRAME_slots(header), payload);
  let 'count = slot_count(slots);
  assert('count >= 0);
  let bytes = get_slice_int(64, 8 * count, 0);
  if count > 0 then {
    let location : address = implicit_location(stack_segment, top - bytes);
    let context = access_context_of(location, 8 * count, ACCESS_STORE, false);
    let checked : checked_access = try check_access(context, 8 * count, ACCESS_STORE) catch {
      Event(_, payload) => return failed_frame(payload),
    };
    var rest = checked.translations;
    while not(is_empty(rest)) do {
      match rest {
        one :: others => {
          if one.mmio_class | device(one.physical) then
            return failed_frame(page_payload(context, Some(checked.linear), 0b000));
          rest = others
        },
        [||] => (),
      }
    };
    physical_write(8 * count, checked.translations, slots_bits(count, slots))
  };
  if user_origin then {
    UPC = d.saved_pc;
    USP = SP;
    UCS = CS;
    UDS = DS;
    USS = SS;
    UXS = XS;
    UCTL = [UCTL with FLAGS = FLAGS.bits, STATUS = saved_status.bits, V = 0b1];
    UINFO = Mk_UINFO_value(event_user_info([UINFO with EVENT_CODE = d.code].bits))
  };
  SS = *stack_segment;
  SP = top - bytes;
  CS = ECS;
  DS = EDS;
  XS = EXS;
  set_next_pc(EPC);
  let depth = if user_origin then 0x1 else STATUS[EDEPTH] + 1;
  let outer = if user_origin then 0b1 else STATUS[UO];
  STATUS = [
    STATUS with
      PM = 0b1,
      EA = 0b1,
      IE = 0b0,
      TF = 0b0,
      RF = 0b0,
      NI = if d.nmi then 0b1 else STATUS[NI],
      EDEPTH = depth,
      UO = outer
  ];
  if d.failure then DFA = 0b1;
  if d.nmi then ECR[NMI_P] = 0b0;
  REPEAT_CONTROL[ACTIVE] = 0b0;
  continued_status = None();
  halted = false;
  event_enter();
  fence(FENCE_ALL);
  None()
}

val shuts_down : delivery -> bool
function shuts_down(d) = (d.exception & ECR[V] == 0b0) | STATUS[EDEPTH] == 0xF

// The delivery of an event. A failed entry makes no change, and the delivery-failure event of the failed stage
// follows with the same context, a trigger event's saved STATUS.RF of 1 included; its error code gives the event code
// of the failed delivery and the addresses of the failed frame access.
// The result is true when the entry of the delivery itself commits.
val deliver_entered : delivery -> bool
function deliver_entered(d) = {
  if shuts_down(d) then { shutdown = true; false }
  else match enter(d) {
    None() => true,
    Some(failed) => {
      if DFA == 0b1 | d.failure then shutdown = true
      else {
        let failure : delivery = struct {
          code = event_code(failed.stage),
          frame = event_frame_type(failed.stage),
          stack = EVENT_STACK_FAULT,
          nmi = false,
          exception = true,
          failure = true,
          trigger = d.trigger,
          saved_pc = d.saved_pc,
          payload = struct {
            ERROR_CODE = [Mk_DELIVERY_FAILURE_ERROR_CODE(sail_zeros(64)) with
              EVENT_AUX_VALID = 0b1,
              FAULT_EA_VALID = if is_some(failed.fault_ea) then 0b1 else 0b0,
              FAULT_LINEAR_VALID = if is_some(failed.fault_linear) then 0b1 else 0b0].bits,
            FAULT_EA = match failed.fault_ea { Some(ea) => ea, None() => sail_zeros(64) },
            FAULT_LINEAR = match failed.fault_linear { Some(linear) => linear, None() => sail_zeros(64) },
            EVENT_AUX = sail_zero_extend(d.code, 64),
          },
        };
        if shuts_down(failure) then shutdown = true
        else match enter(failure) {
          None() => (),
          Some(_) => shutdown = true,
        }
      };
      false
    },
  }
}

$[sail_helper "Events"]
val deliver : delivery -> unit
function deliver(d) = {
  let _ = deliver_entered(d);
  ()
}

// The U-bank return: restore the user context from the user context bank. The result is the saved FLAGS value.
val bank_return : unit -> bits(16)
function bank_return() = {
  let saved = Mk_STATUS_value(UCTL[STATUS]);
  if not(valid_segment(UCS) & valid_segment(UDS) & valid_segment(USS) & valid_segment(UXS) & valid_user_status(saved))
  then raise_event(INVALID_CONTROL_TRANSITION);
  let flags = UCTL[FLAGS];
  set_next_pc(UPC);
  SP = USP;
  CS = UCS;
  DS = UDS;
  SS = USS;
  XS = UXS;
  STATUS = saved;
  UCTL[V] = 0b0;
  DFA = 0b0;
  event_bank_return(UINFO.bits);
  flags
}

// The stacked return: restore the context from the event frame at SS:SP. The result is the saved FLAGS value.
val stacked_return : unit -> bits(16)
function stacked_return() = {
  let location : address = implicit_location(ref SS, SP);
  let control = Mk_FRAME_FRAME_CONTROL(read_memory(location));
  if (control.bits & FRAME_FRAME_CONTROL_reserved) != sail_zeros(64)
     | is_none(frame_type_of(control[FRAME_TYPE], control[FRAME_SIZE]))
  then raise_event(INVALID_CONTROL_TRANSITION);
  let saved = Mk_STATUS_value(control[STATUS]);
  if unsigned(saved[EDEPTH]) + 1 != unsigned(STATUS[EDEPTH]) | saved[UO] != STATUS[UO]
     | (saved[PM] == 0b0 & not(valid_user_status(saved)))
  then raise_event(INVALID_CONTROL_TRANSITION);
  let 'bytes = 8 * unsigned(control[FRAME_SIZE]);
  assert('bytes >= 64);
  let frame = physical_read(bytes, translate_access(location, bytes, ACCESS_LOAD, user_domain()));
  let header = FRAME_of_bits(frame[511 .. 0]);
  let cs = Mk_SEGMENT_value(header.SAVED_CS);
  let ds = Mk_SEGMENT_value(header.SAVED_DS);
  let ss = Mk_SEGMENT_value(header.SAVED_SS);
  let xs = Mk_SEGMENT_value(header.SAVED_XS);
  if not(valid_segment(cs) & valid_segment(ds) & valid_segment(ss) & valid_segment(xs))
  then raise_event(INVALID_CONTROL_TRANSITION);
  let flags = control[FLAGS];
  set_next_pc(header.SAVED_PC);
  SP = header.SAVED_SP;
  CS = cs;
  DS = ds;
  SS = ss;
  XS = xs;
  STATUS = saved;
  DFA = control[SAVED_DFA];
  event_stacked_return(control.bits);
  flags
}

// ERET: the return source, then the U-bank return or the stacked return. The result is the saved FLAGS value, which
// the FLAGS write of ERET takes.
$[sail_helper "Events"]
val event_return : unit -> bits(16)
function event_return() = {
  let bank = UCTL[V] == 0b1;
  let direct = STATUS[PM] == 0b1 & STATUS[EA] == 0b0 & STATUS[EDEPTH] == 0x0 & STATUS[UO] == 0b0 & bank;
  let outer = STATUS[EA] == 0b1 & STATUS[EDEPTH] == 0x1 & STATUS[UO] == 0b1 & bank;
  let flags : bits(16) = if direct | outer then bank_return()
    else if STATUS[EA] == 0b1 then stacked_return()
    else raise_event(INVALID_CONTROL_TRANSITION);
  fence(FENCE_ALL);
  flags
}

// A warm reset, as the Reset section of the Events chapter gives: each register and control register takes its warm
// reset value, which ends the repeat state, the interrupt file clears each pending and enable bit, an NMI that is not
// delivered is discarded (U-275), every trigger slot is disabled and the TLBs are invalidated. Execution continues at
// the PC that the reset gives.
$[sail_helper "Events"]
val warm_reset : unit -> unit
function warm_reset() = {
  warm_reset_registers();
  interrupt_pending = [||];
  interrupt_enabled = [||];
  nmi_posted = false;
  disable_trigger_slots();
  invalidate_all();
  set_next_pc(PC)
}

// A cold reset, which the platform starts with its platform values, as the Reset section of the Events chapter gives:
// each register and control register takes its cold reset value, which ends the repeat state, the interrupt file
// clears each pending and enable bit, an NMI that is not delivered is discarded, every trigger slot is disabled, the
// TLBs are invalidated and the logical processor leaves the halted state and shutdown. Execution starts at the PC
// that the reset gives.
val cold_reset : platform_reset_values -> unit
function cold_reset(platform) = {
  cold_reset_registers(platform);
  interrupt_pending = [||];
  interrupt_enabled = [||];
  nmi_posted = false;
  continued_status = None();
  disable_trigger_slots();
  invalidate_all();
  halted = false;
  shutdown = false
}
