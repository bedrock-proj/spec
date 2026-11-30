val FSAVE : operand(64) -> unit
function FSAVE(record) = {
  save_FP_USER(read(record), FP_STATE_MODIFIED == 0b1)
}
