// The step of the logical processor at an instruction boundary, as the Event Priority and the Interrupt and NMI
// Admission sections of the Events chapter give: an admitted NMI, else an admitted maskable interrupt, else the next
// iteration of a repeat in progress, else the next instruction. In the halted state the processor executes no
// instruction; the delivery of an admitted NMI or interrupt ends the halted state.

// An NMI from its source: the source has posted it, with its selector, and its entry has not committed.
register nmi_posted : bool
register nmi_selector : bits(24)

val interrupt_admitted : unit -> bool
function interrupt_admitted() =
  ECR[V] == 0b1 & STATUS[IE] == 0b1 & unsigned(STATUS[EDEPTH]) < unsigned(ECR[MAX_EDEPTH])
  & interrupt_top() != sail_zeros(24)

// The next instruction: its fetch, its decode and its execution. Sequential execution advances PC by the encoded
// length of the instruction: next_pc is the address of the following instruction unless the instruction sets it. An
// event of the instruction is delivered instead, and next_pc is then the address that the delivery sets, or PC.
val execute_next : unit -> unit
function execute_next() = {
  let start = PC;
  try {
    let next = fetch_instruction();
    set_next_pc(next_instruction_address());
    execute(next)
  } catch {
    Event(raised) => {
      let addresses : exception_addresses = struct {
        instruction = start,
        following = next_instruction_address(),
        source = start,
      };
      set_next_pc(start);
      deliver(exception_delivery(raised, addresses, no_payload))
    },
  }
}

// One iteration of the repeat in progress, as the Iterations and Repeat Condition sections of the Repeated Scalar
// Execution chapter give: the body, the decrement of the counter, whose writes by the body have no effect, and the test
// of the condition on the flags of the observed value, as one commit step. An event of the iteration saves the address
// of the REP or REPcc.
val iterate : (fetched_instruction, operand(64)) -> unit
function iterate(body, counter) = {
  let before = read(counter);
  instruction_bytes = body.bytes;
  try {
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
    }
  } catch {
    Event(raised) => {
      let addresses : exception_addresses = struct {instruction = REPEAT_PC, following = REPEAT_PC, source = REPEAT_PC};
      set_next_pc(REPEAT_PC);
      deliver(exception_delivery(raised, addresses, no_payload))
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
    halted = false;
    if deliver_entered(source_delivery(EVENT_CLASS_NMI, nmi_selector, boundary_pc())) then nmi_posted = false
  } else if interrupt_admitted() then {
    halted = false;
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
