val SET : operand(64) -> unit
function SET(dst) = {
  write(dst, integer_bits(1))
}
