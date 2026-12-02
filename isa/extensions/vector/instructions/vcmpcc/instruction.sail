val VCMPcc : forall 'e, 'e in {8, 16, 32, 64}.
  (int('e), CONDITION_CODE, operand(PREDICATE_width), operand(VECTOR_width), operand(VECTOR_width),
   operand(PREDICATE_width)) -> unit
function VCMPcc(size, cc, govern, lhs, rhs, dst) = {
  let count = element_count(size);
  let active = predicate_elements(count, size, read(govern));
  let left = vector_elements(count, size, read(lhs));
  let right = read_elements(count, size, active, rhs);
  var result = elements_between(count, 0, 0);
  foreach (i from 0 to count - 1) if active[i] then {
    let difference = integer_subtract(left[i], right[i], 0b0);
    result[i] = condition_test(cc, difference.Z, difference.N, difference.C, difference.V)
  };
  write(dst, predicate_value(size, result))
}
