val VSAVE : operand(64) -> unit
function VSAVE(record) = {
  save_VECTOR_USER(read(record), VECTOR_STATE_MODIFIED == 0b1)
}
