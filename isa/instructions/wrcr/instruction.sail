val WRCR : (operand(64), bits(16)) -> unit
function WRCR(src, dst) = {
  write_control_register(dst, read(src))
}
