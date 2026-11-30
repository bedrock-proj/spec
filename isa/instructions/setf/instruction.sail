val SETF : operand(16) -> unit
function SETF(flags_bitmap) = {
  write_flags_SETF(read(flags_bitmap))
}
