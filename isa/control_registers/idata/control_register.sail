// The interrupt file of the logical processor, which IDATA views: a pending bit and an enable bit for each interrupt
// identity. interrupt_pending holds the identities whose pending bit is 1, and interrupt_enabled those whose enable
// bit is 1. ISEL.WORD selects identities 64 x WORD through 64 x WORD + 63. Reset clears every bit.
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

val writable_IDATA : unit -> bool
function writable_IDATA() = ISEL[BANK] != 0b00

val validate_IDATA : bits(64) -> unit
function validate_IDATA(value) = {
  foreach (bit from 0 to 63) {
    let identity = unsigned(ISEL[WORD]) * 64 + bit;
    if value[bit] == bitone & (identity == 0 | identity > unsigned(ICAP[MAX_ID])) then
      raise_event(RESERVED_CONTROL_BITS)
  }
}

// Bank one sets each pending bit whose source bit is one, bank two clears it, and bank three replaces the enable word.
val commit_IDATA : bits(64) -> unit
function commit_IDATA(value) = {
  foreach (bit from 0 to 63) {
    let identity = get_slice_int(24, unsigned(ISEL[WORD]) * 64 + bit, 0);
    match ISEL[BANK] {
      0b01 => if value[bit] == bitone then interrupt_pending = identity_set(identity, bitone, interrupt_pending),
      0b10 => if value[bit] == bitone then interrupt_pending = identity_set(identity, bitzero, interrupt_pending),
      _ => interrupt_enabled = identity_set(identity, value[bit], interrupt_enabled),
    }
  }
}
