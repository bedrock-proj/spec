val PTRUE : forall 'e, 'e in {8, 16, 32, 64}.
  (int('e), operand(PREDICATE_width)) -> unit
function PTRUE(size, dst) = {
  let count = element_count(size);
  write(dst, predicate_value(size, elements_between(count, 0, count)))
}
