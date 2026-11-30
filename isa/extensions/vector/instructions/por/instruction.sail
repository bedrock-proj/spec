val POR : (operand(PREDICATE_width), operand(PREDICATE_width)) -> unit
function POR(src, dst) = {
  write(dst, packed_predicate(read(src) | read(dst)))
}
