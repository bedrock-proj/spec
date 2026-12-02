// Raising an event with the values of the payload slots of its frame, as the Frame Types and Payloads section of the
// Events chapter gives. The entry that delivers it is in entry.sail.

union exception = {
  Event : (event, FRAME_payload),
}

// The payload of an event that produces no payload value: every slot is 0.
let no_payload : FRAME_payload = struct {
  ERROR_CODE = sail_zeros(64),
  FAULT_EA = sail_zeros(64),
  FAULT_LINEAR = sail_zeros(64),
  EVENT_AUX = sail_zeros(64),
}

$[sail_helper "Events"]
val raise_event : forall ('a : Type). event -> 'a
function raise_event(raised) = throw(Event(raised, no_payload))

val raise_event_payload : forall ('a : Type). (event, FRAME_payload) -> 'a
function raise_event_payload(raised, payload) = throw(Event(raised, payload))

// The interrupt file of the logical processor, the source of maskable interrupts, which IDATA and ITOP view: a pending
// bit and an enable bit for each interrupt identity. interrupt_pending holds the identities whose pending bit is 1, and
// interrupt_enabled those whose enable bit is 1. ISEL.WORD selects identities 64 x WORD through 64 x WORD + 63. Reset
// clears every bit.
register interrupt_pending : list(bits(24)) = [||]
register interrupt_enabled : list(bits(24)) = [||]

val identity_in : (bits(24), list(bits(24))) -> bool
function identity_in(identity, identities) = match identities {
  [||] => false,
  first :: rest => first == identity | identity_in(identity, rest),
}

val identity_without : (bits(24), list(bits(24))) -> list(bits(24))
function identity_without(identity, identities) = match identities {
  [||] => [||],
  first :: rest => if first == identity then identity_without(identity, rest) else first :: identity_without(identity, rest),
}

// The identities with the bit of identity set to bit.
val identity_set : (bits(24), bit, list(bits(24))) -> list(bits(24))
function identity_set(identity, bit, identities) = {
  let others = identity_without(identity, identities);
  if bit == bitone then identity :: others else others
}

// A post of an interrupt identity to the interrupt file: it sets the pending bit of the identity.
$[sail_helper "Events"]
val post_interrupt : bits(24) -> unit
function post_interrupt(identity) = interrupt_pending = identity_set(identity, bitone, interrupt_pending)

// An NMI from its source: the source has posted it, with its selector, and its entry has not committed. A warm reset
// discards it (U-275).
register nmi_posted : bool
register nmi_selector : bits(24)

// One tick of the timebase, which the platform gives at the rate of the implementation (Time chapter): TIMEBASE
// advances by one, and the value after 2^64 - 1 is 0. When the timebase reaches the deadline of an armed timer, the
// timer expires: it posts its identity and clears DEADLINE_CONTROL.ARMED as one transition.
val timebase_tick : unit -> unit
function timebase_tick() = {
  TIMEBASE = TIMEBASE + 0x0000000000000001;
  if DEADLINE_CONTROL[ARMED] == 0b1 & TIMEBASE == DEADLINE then {
    post_interrupt(DEADLINE_CONTROL[IDENTITY]);
    DEADLINE_CONTROL[ARMED] = 0b0
  }
}
