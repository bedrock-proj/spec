val RDFFLAGS : operand(64) -> unit
function RDFFLAGS(dst) = {
  write(dst, zero_extend(FFLAGS.bits))
}
