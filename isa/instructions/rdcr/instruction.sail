val RDCR : (bits(16), operand(64)) -> unit
function RDCR(src, dst) = {
  write(dst, read_control_register(src))
}
