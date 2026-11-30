val RDFLAGS : operand(64) -> unit
function RDFLAGS(dst) = {
  write(dst, zero_extend(FLAGS.bits))
}
