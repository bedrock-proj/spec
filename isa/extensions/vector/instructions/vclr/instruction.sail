val VCLR : operand(VECTOR_width) -> unit
function VCLR(dst) = {
  write(dst, zeros())
}
