val VRESTORE : operand(64) -> unit
function VRESTORE(record) = {
  let saved = read_VECTOR_USER(read(record));
  restore_VECTOR_USER(saved);
  VECTOR_STATE_MODIFIED = if saved.PRESENCE_V == 0x00000000 & saved.PRESENCE_P == 0x0000 then 0b0 else 0b1
}
