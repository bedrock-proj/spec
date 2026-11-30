val RDFSTATUS : operand(64) -> unit
function RDFSTATUS(dst) = {
  write(dst, zero_extend(FSTATUS.bits))
}
