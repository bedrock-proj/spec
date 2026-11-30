val WRFLAGS : operand(16) -> unit
function WRFLAGS(src) = {
  write_flags_WRFLAGS(read(src))
}
