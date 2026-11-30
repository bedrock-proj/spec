val SSAVE : operand(64) -> unit
function SSAVE(record) = {
  save_BASE_SUPERVISOR(read(record))
}
