val VTESTNZ : forall 'e, 'e in {8, 16, 32, 64}.
  (int('e), operand(PREDICATE_width), operand(VECTOR_width), operand(VECTOR_width), operand(PREDICATE_width)) -> unit
function VTESTNZ(size, govern, lhs, rhs, dst) = {
  let count = element_count(size);
  let active = predicate_elements(count, size, read(govern));
  let left = vector_elements(count, size, read(lhs));
  let right = read_elements(count, size, active, rhs);
  var result = elements_between(count, 0, 0);
  foreach (i from 0 to count - 1) result[i] = active[i] & (left[i] & right[i]) != zeros();
  write(dst, predicate_value(size, result))
}
