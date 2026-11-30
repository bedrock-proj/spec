val CFISSAVE : operand(64) -> unit
function CFISSAVE(record) = {
  save_CFI_SUPERVISOR(read(record))
}
