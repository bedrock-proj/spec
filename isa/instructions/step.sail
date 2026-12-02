// The step of the logical processor at an instruction boundary, as the Event Priority and the Interrupt and NMI
// Admission sections of the Events chapter give: an admitted NMI, else an admitted maskable interrupt, else the next
// iteration of a repeat in progress, else the next instruction. In the halted state the processor executes no
// instruction; the delivery of an admitted NMI or interrupt ends the halted state.

val interrupt_admitted : unit -> bool
function interrupt_admitted() =
  ECR[V] == 0b1 & STATUS[IE] == 0b1 & unsigned(STATUS[EDEPTH]) < unsigned(ECR[MAX_EDEPTH])
  & interrupt_top() != sail_zeros(24)

// The evaluation of the triggers of a trace unit whose sampled STATUS.RF is 0, as the Evaluation Before the Effect
// section of the Debug Events and Triggers chapter gives: while a slot is active, the instruction at address executes
// once with no effect outside the registers, and then every register takes back its value. The execution address is
// compared when execution is true: at the start of the trace unit. The result is the match of the lowest-numbered slot,
// or None when no slot matches or an event of the instruction comes first. The events that come after the trigger
// events (U-272) do not end the evaluation: FLOATING_POINT_EXCEPTION is not raised during it, and an event after the
// instruction completes, whose saved PC is the following instruction, leaves the matches of the instruction.
val evaluate_triggers : (instruction, bits(64), bool) -> option(trigger_hit)
function evaluate_triggers(executing, address, execution) =
  if not(any_slot_active(trigger_slots)) then None()
  else {
    let saved = save_model_state();
    trigger_trial = true;
    if execution then execution_trigger(address);
    let completes : bool = try {
      execute(executing);
      true
    } catch {
      Event(raised, _) => event_saved_pc(raised) == SAVED_PC_FOLLOWING,
    };
    let found = trigger_found;
    restore_model_state(saved);
    if completes then found else None()
  }

// The event of a trigger match, before any effect of the instruction, with the saved PC saved.
val deliver_trigger : (trigger_hit, bits(64)) -> unit
function deliver_trigger(found, saved) = {
  let addresses : exception_addresses = struct {instruction = saved, following = saved, source = saved};
  set_next_pc(saved);
  deliver({exception_delivery(found.raised, addresses, found.payload) with trigger = true})
}

// The end of a trace unit that commits, as the Single Step and the Resume Flag section gives: with the STATUS sampled
// at its start, a sampled STATUS.RF of 1 is cleared; else a sampled STATUS.TF of 1 raises SINGLE_STEP. Its saved PC is
// the start of the next trace unit: the REP or REPcc while the repeat goes on, else next_pc. The step delivers it before
// it admits an NMI or an interrupt, as the Event Priority section of the Events chapter gives.
val end_trace_unit : STATUS_value -> unit
function end_trace_unit(sampled) =
  if sampled[RF] == 0b1 then STATUS[RF] = 0b0
  else if sampled[TF] == 0b1 then {
    let next = if repeating() then REPEAT_PC else next_pc;
    let addresses : exception_addresses = struct {instruction = PC, following = next, source = next};
    deliver(exception_delivery(SINGLE_STEP, addresses, no_payload))
  }

// The count of an instruction or a repeat iteration that commits, as the descriptions of INSTRET and PMC give: while
// PMC.EN is 1, INSTRET advances by one, modulo 2^64.
val count_commit : unit -> unit
function count_commit() = if PMC[EN] == 0b1 then INSTRET = INSTRET + 0x0000000000000001

// The next instruction: its fetch, its decode, the evaluation of its triggers and its execution, as one trace unit
// that samples STATUS at its start. Sequential execution advances PC by the encoded length of the instruction: next_pc
// is the address of the following instruction unless the instruction sets it. An event of the instruction is
// delivered instead, and next_pc is then the address that the delivery sets, or PC. A REP or REPcc that starts a
// repeat does not end its trace unit, which includes the first iteration. An instruction that continues keeps its
// trace unit: its next execution takes the sampled STATUS and does not compare its address again.
val execute_next : unit -> unit
function execute_next() = {
  let start = PC;
  let (sampled, continued) : (STATUS_value, bool) = match continued_status {
    Some(status) => (status, true),
    None() => (STATUS, false),
  };
  continued_status = None();
  instruction_continues = false;
  try {
    let next = fetch_instruction();
    set_next_pc(next_instruction_address());
    let hit = if sampled[RF] == 0b0 then evaluate_triggers(next, start, not(continued)) else None();
    match hit {
      Some(found) => deliver_trigger(found, start),
      None() => {
        execute(next);
        if instruction_continues then continued_status = Some(sampled)
        else {
          count_commit();
          if not(repeating()) then end_trace_unit(sampled)
        }
      },
    }
  } catch {
    Event(raised, payload) => {
      // An event after the instruction completes (EXPLICIT_BREAKPOINT, SYSTEM_CALL) ends a trace unit that commits:
      // a sampled RF of 1 is cleared, and its entry clears TF, so no SINGLE_STEP follows (U-273).
      if event_saved_pc(raised) == SAVED_PC_FOLLOWING then {
        count_commit();
        if sampled[RF] == 0b1 then STATUS[RF] = 0b0
      };
      let addresses : exception_addresses = struct {
        instruction = start,
        following = next_instruction_address(),
        source = start,
      };
      set_next_pc(start);
      deliver(exception_delivery(raised, addresses, payload))
    },
  }
}

// One iteration of the repeat in progress, as the Iterations and Repeat Condition sections of the Repeated Scalar
// Execution chapter give: the evaluation of the triggers of the body, then the body, the decrement of the counter,
// whose writes by the body have no effect, and the test of the condition on the flags of the observed value, as one
// commit step and one trace unit. An event of the iteration saves the address of the REP or REPcc.
val iterate : (fetched_instruction, operand(64)) -> unit
function iterate(body, counter) = {
  let before = read(counter);
  let sampled = STATUS;
  instruction_bytes = body.bytes;
  try {
    let hit = if sampled[RF] == 0b0 then evaluate_triggers(body.decoded, PC, true) else None();
    match hit {
      Some(found) => deliver_trigger(found, REPEAT_PC),
      None() => {
        execute(body.decoded);
        let remaining = before - 0x0000000000000001;
        write(counter, remaining);
        let z = flag_bit(repeat_observed == sail_zeros(64));
        let n = [repeat_observed[repeat_observed_bits - 1]];
        let condition = CONDITION_CODE_bits_backwards(REPEAT_CONTROL[CONDITION]);
        if remaining != sail_zeros(64) & condition_test(condition, z, n, 0b0, 0b0) then set_next_pc(PC)
        else {
          REPEAT_CONTROL[ACTIVE] = 0b0;
          set_next_pc(next_instruction_address())
        };
        count_commit();
        end_trace_unit(sampled)
      },
    }
  } catch {
    Event(raised, payload) => {
      let addresses : exception_addresses = struct {instruction = REPEAT_PC, following = REPEAT_PC, source = REPEAT_PC};
      set_next_pc(REPEAT_PC);
      deliver(exception_delivery(raised, addresses, payload))
    },
  }
}

val execute_iteration : unit -> unit
function execute_iteration() = match (repeat_body, repeat_counter) {
  (Some(body), Some(counter)) => iterate(body, counter),
  _ => assert(false, "a repeat in progress has a body and a counter"),
}

// The address that an event admitted at this boundary saves: the REP or REPcc of a repeat in progress, else PC.
val boundary_pc : unit -> bits(64)
function boundary_pc() = if repeating() then REPEAT_PC else PC

val step_at_boundary : unit -> unit
function step_at_boundary() =
  if shutdown then ()
  else if nmi_posted & ECR[V] == 0b1 & STATUS[NI] == 0b0 then {
    if deliver_entered(source_delivery(EVENT_CLASS_NMI, nmi_selector, boundary_pc())) then nmi_posted = false
  } else if interrupt_admitted() then {
    let identity = interrupt_top();
    if deliver_entered(source_delivery(EVENT_CLASS_INTERRUPT, identity, boundary_pc())) then
      interrupt_pending = identity_set(identity, bitzero, interrupt_pending)
  } else {
    if nmi_posted then ECR[NMI_P] = 0b1;
    if halted then () else if repeating() then execute_iteration() else execute_next()
  }

// One step: PC takes next_pc after it. A step that changes no address leaves PC unchanged.
val step : unit -> unit
function step() = {
  set_next_pc(PC);
  step_at_boundary();
  PC = next_pc
}
