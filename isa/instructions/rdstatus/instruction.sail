val RDSTATUS : operand(64) -> unit
function RDSTATUS(dst) = {
  write(dst, zero_extend(STATUS.bits))
}
