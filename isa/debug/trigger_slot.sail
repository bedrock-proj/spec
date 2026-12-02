// The trigger slots of the logical processor and their evaluation, as the Trigger Slots, Matching and Evaluation
// Before the Effect sections of the Debug Events and Triggers chapter give.

// The number of trigger slots of the implementation, as the PARAMETERS index of the DEBUG_TRIGGERS leaf of CPUID
// reports it.
register trigger_slot_count : range(4, 65535)

// The words of the slots that software has written, by slot number. A slot that the list does not hold has every word
// 0. The slots belong to the logical processor: event entry and ERET do not change them.
register trigger_slots : list((int, TRIGGER_SLOT)) = [||]

val trigger_slot_in : (int, list((int, TRIGGER_SLOT))) -> TRIGGER_SLOT
function trigger_slot_in(number, slots) = match slots {
  [||] => TRIGGER_SLOT_zero,
  (held, slot) :: rest => if held == number then slot else trigger_slot_in(number, rest),
}

val trigger_slot : int -> TRIGGER_SLOT
function trigger_slot(number) = trigger_slot_in(number, trigger_slots)

val trigger_slots_without : (int, list((int, TRIGGER_SLOT))) -> list((int, TRIGGER_SLOT))
function trigger_slots_without(number, slots) = match slots {
  [||] => [||],
  (held, slot) :: rest =>
    if held == number then trigger_slots_without(number, rest) else (held, slot) :: trigger_slots_without(number, rest),
}

val set_trigger_slot : (int, TRIGGER_SLOT) -> unit
function set_trigger_slot(number, slot) = trigger_slots = (number, slot) :: trigger_slots_without(number, trigger_slots)

val trigger_slot_active : TRIGGER_SLOT -> bool
function trigger_slot_active(slot) = slot.CONFIG[VALID] == 0b1

val trigger_slots_disabled : list((int, TRIGGER_SLOT)) -> list((int, TRIGGER_SLOT))
function trigger_slots_disabled(slots) = match slots {
  [||] => [||],
  (held, slot) :: rest => (held, {slot with CONFIG = [slot.CONFIG with VALID = 0b0]}) :: trigger_slots_disabled(rest),
}

// Warm and cold reset disable every trigger slot.
val disable_trigger_slots : unit -> unit
function disable_trigger_slots() = trigger_slots = trigger_slots_disabled(trigger_slots)

val any_slot_active : list((int, TRIGGER_SLOT)) -> bool
function any_slot_active(slots) = match slots {
  [||] => false,
  (_, slot) :: rest => trigger_slot_active(slot) | any_slot_active(rest),
}

// The activation of a slot, as the description of DTRDATA gives: LOW is less than HIGH, the slot matches at least one
// access kind and at least one domain, and every reserved bit of CONFIG is 0.
val trigger_slot_valid : TRIGGER_SLOT -> bool
function trigger_slot_valid(slot) = {
  let controls = slot.CONFIG;
  unsigned(slot.LOW) < unsigned(slot.HIGH)
  & (controls[MATCH_EXECUTE] == 0b1 | controls[MATCH_READ] == 0b1 | controls[MATCH_WRITE] == 0b1)
  & (controls[MATCH_USER] == 0b1 | controls[MATCH_SUPERVISOR] == 0b1)
  & (controls.bits & TRIGGER_SLOT_CONFIG_reserved) == sail_zeros(64)
}

// What a match compares: an execution or a data access, which reads, writes or both; the bytes from start, each
// address modulo 2^64; and the domain, user or supervisor.
struct trigger_test = {
  execute : bool,
  reads : bool,
  writes : bool,
  start : bits(64),
  bytes : int,
  user : bool,
}

// Whether a byte of the test is in the range [LOW, HIGH) of the slot. The range of a slot does not wrap.
val trigger_slot_covers : (TRIGGER_SLOT, trigger_test) -> bool
function trigger_slot_covers(slot, test) = {
  var covered : bool = false;
  foreach (k from 0 to test.bytes - 1) {
    let byte = emod_int(unsigned(test.start) + k, pow2(64));
    if unsigned(slot.LOW) <= byte & byte < unsigned(slot.HIGH) then covered = true
  };
  covered
}

val trigger_slot_matches : (TRIGGER_SLOT, trigger_test) -> bool
function trigger_slot_matches(slot, test) = {
  let controls = slot.CONFIG;
  let kind = if test.execute then controls[MATCH_EXECUTE] == 0b1
    else (test.reads & controls[MATCH_READ] == 0b1) | (test.writes & controls[MATCH_WRITE] == 0b1);
  let domain = if test.user then controls[MATCH_USER] == 0b1 else controls[MATCH_SUPERVISOR] == 0b1;
  trigger_slot_active(slot) & kind & domain & trigger_slot_covers(slot, test)
}

// The lowest-numbered slot of the list that matches the test.
val lowest_matching_slot : (list((int, TRIGGER_SLOT)), trigger_test) -> option(int)
function lowest_matching_slot(slots, test) = match slots {
  [||] => None(),
  (number, slot) :: rest => match lowest_matching_slot(rest, test) {
    Some(lower) if lower < number => Some(lower),
    other => if trigger_slot_matches(slot, test) then Some(number) else other,
  },
}

// A match: the slot that raises the event, the event and the payload of its frame.
struct trigger_hit = {
  slot : int,
  raised : event,
  payload : FRAME_payload,
}

// The evaluation of the triggers of a trace unit. While trigger_trial is true the step executes the instruction or the
// iteration once to evaluate its triggers: each data access records its match after its checks, and no access writes
// memory. trigger_found then holds the match of the lowest-numbered slot, and of the first access that matched it.
register trigger_trial : bool = false
register trigger_found : option(trigger_hit) = None()

val record_trigger_hit : trigger_hit -> unit
function record_trigger_hit(hit) = match trigger_found {
  Some(found) => if hit.slot < found.slot then trigger_found = Some(hit),
  None() => trigger_found = Some(hit),
}

// The match of the execution of the instruction at address in the current privilege mode.
val execution_trigger : bits(64) -> unit
function execution_trigger(address) = {
  let test : trigger_test = struct {
    execute = true,
    reads = false,
    writes = false,
    start = address,
    bytes = 1,
    user = STATUS[PM] == 0b0,
  };
  match lowest_matching_slot(trigger_slots, test) {
    Some(number) => record_trigger_hit(struct {
      slot = number,
      raised = EXECUTION_BREAKPOINT,
      payload = struct {
        ERROR_CODE = [Mk_EXECUTION_BREAKPOINT_ERROR_CODE(sail_zeros(64)) with
          TRIGGER_SLOT = get_slice_int(16, number, 0)].bits,
        FAULT_EA = sail_zeros(64),
        FAULT_LINEAR = sail_zeros(64),
        EVENT_AUX = sail_zeros(64),
      },
    }),
    None() => (),
  }
}

// The match of a data access during the evaluation of the triggers: its effective address before segment
// pre-translation, its linear address, its bytes, whether it reads, writes or both (an atomic read-modify-write), its
// domain, whether it is MMIO and the memory-operand number of its explicit operand.
val data_trigger : (bits(64), bits(64), int, bool, bool, bool, bool, option(int)) -> unit
function data_trigger(start, linear, bytes, reads, writes, user, mmio, memory_operand) =
  if trigger_trial then {
    let test : trigger_test = struct {
      execute = false,
      reads = reads,
      writes = writes,
      start = start,
      bytes = bytes,
      user = user,
    };
    match lowest_matching_slot(trigger_slots, test) {
      Some(number) => record_trigger_hit(struct {
        slot = number,
        raised = if reads & writes then ATOMIC_MEMORY_WATCHPOINT
          else if writes then MEMORY_WRITE_WATCHPOINT
          else MEMORY_READ_WATCHPOINT,
        payload = struct {
          ERROR_CODE = [Mk_MEMORY_WATCHPOINT_ERROR_CODE(sail_zeros(64)) with
            LINEAR_VALID = 0b1,
            MMIO = if mmio then 0b1 else 0b0,
            USER_DOMAIN = if user then 0b1 else 0b0,
            ACCESS_SIZE = get_slice_int(16, bytes, 0),
            OPERAND = match memory_operand {
              Some(operand) => get_slice_int(8, operand, 0),
              None() => 0xFF,
            },
            TRIGGER_SLOT = get_slice_int(16, number, 0)].bits,
          FAULT_EA = start,
          FAULT_LINEAR = linear,
          EVENT_AUX = sail_zeros(64),
        },
      }),
      None() => (),
    }
  }
