val PTAIL : forall 'e, 'e in {8, 16, 32, 64}.
  (int('e), operand(64), operand(PREDICATE_width)) -> unit
function PTAIL(size, count, dst) = {
  let elements = element_count(size);
  let boundary = as_unsigned(read(count)) % elements;
  write(dst, predicate_value(size, elements_between(elements, 0, boundary)))
}
