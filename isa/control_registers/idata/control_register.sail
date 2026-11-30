// Bank zero reads the pending bits and bank three the enable bits of the selected word; banks one and two read as
// zero. The bits of identity 0 and of identities above ICAP.MAX_ID are reserved and read as zero.
val read_IDATA : unit -> bits(64)
function read_IDATA() = {
  var value : bits(64) = sail_zeros(64);
  foreach (bit from 0 to 63) {
    let number = unsigned(ISEL[WORD]) * 64 + bit;
    let identity = get_slice_int(24, number, 0);
    let set : bool = match ISEL[BANK] {
      0b00 => identity_in(identity, interrupt_pending),
      0b11 => identity_in(identity, interrupt_enabled),
      _ => false,
    };
    if set & number != 0 & number <= unsigned(ICAP[MAX_ID]) then value[bit] = bitone
  };
  value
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
