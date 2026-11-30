val PNOT : operand(PREDICATE_width) -> unit
function PNOT(dst) = {
  write(dst, packed_predicate(not(read(dst))))
}
