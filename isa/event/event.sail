// Raising an event. The entry that delivers it is in entry.sail.

union exception = {
  Event : event,
}

$[sail_helper "Events"]
val raise_event : forall ('a : Type). event -> 'a
function raise_event(raised) = throw(Event(raised))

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
