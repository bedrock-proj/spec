val PFALSE : operand(PREDICATE_width) -> unit
function PFALSE(dst) = {
  write(dst, zeros())
}
