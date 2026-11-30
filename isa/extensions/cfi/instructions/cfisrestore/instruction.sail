val CFISRESTORE : operand(64) -> unit
function CFISRESTORE(record) = {
  restore_CFI_SUPERVISOR(read_CFI_SUPERVISOR(read(record)))
}
