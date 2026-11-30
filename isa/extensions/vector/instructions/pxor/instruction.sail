val PXOR : (operand(PREDICATE_width), operand(PREDICATE_width)) -> unit
function PXOR(src, dst) = {
  write(dst, packed_predicate(read(src) ^ read(dst)))
}
