val PAND : (operand(PREDICATE_width), operand(PREDICATE_width)) -> unit
function PAND(src, dst) = {
  write(dst, packed_predicate(read(src) & read(dst)))
}
