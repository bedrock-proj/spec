// The step of the logical processor at an instruction boundary, as the Event Priority and the Interrupt and NMI
// Admission sections of the Events chapter give: an admitted NMI, else an admitted maskable interrupt, else the next
// instruction.

// An NMI from its source: the source has posted it, with its selector, and its entry has not committed.
register nmi_posted : bool
register nmi_selector : bits(24)

// The identity that ITOP gives: the lowest identity whose pending and enable bits are both 1 and that passes
// ITHRESH.THRESHOLD, or 0 when no identity is eligible.
val interrupt_lowest : (list(bits(24)), bits(24)) -> bits(24)
function interrupt_lowest(pending, top) = match pending {
  [||] => top,
  identity :: rest => {
    let threshold = unsigned(ITHRESH[THRESHOLD]);
    let eligible = identity_in(identity, interrupt_enabled) & identity != sail_zeros(24)
      & unsigned(identity) <= unsigned(ICAP[MAX_ID]) & (threshold == 0 | unsigned(identity) < threshold);
    let lower = top == sail_zeros(24) | unsigned(identity) < unsigned(top);
    interrupt_lowest(rest, if eligible & lower then identity else top)
  },
}

val interrupt_top : unit -> bits(24)
function interrupt_top() = interrupt_lowest(interrupt_pending, sail_zeros(24))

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

val step_at_boundary : unit -> unit
function step_at_boundary() =
  if shutdown then ()
  else if nmi_posted & ECR[V] == 0b1 & STATUS[NI] == 0b0 then {
    if deliver_entered(source_delivery(EVENT_CLASS_NMI, nmi_selector, PC)) then nmi_posted = false
  } else if interrupt_admitted() then {
    let identity = interrupt_top();
    if deliver_entered(source_delivery(EVENT_CLASS_INTERRUPT, identity, PC)) then
      interrupt_pending = identity_set(identity, bitzero, interrupt_pending)
  } else {
    if nmi_posted then ECR[NMI_P] = 0b1;
    execute_next()
  }

// One step: PC takes next_pc after it. A step that changes no address leaves PC unchanged.
val step : unit -> unit
function step() = {
  set_next_pc(PC);
  step_at_boundary();
  PC = next_pc
}
