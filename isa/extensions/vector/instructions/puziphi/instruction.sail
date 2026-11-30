val PUZIPHI : forall 'e, 'e in {8, 16, 32, 64}.
  (int('e), operand(PREDICATE_width), operand(PREDICATE_width), operand(PREDICATE_width)) -> unit
function PUZIPHI(size, lhs, rhs, dst) = {
  let count = element_count(size);
  if count < 2 then raise_event(RESERVED_INSTRUCTION_ENCODING);
  let left = predicate_elements(count, size, read(lhs));
  let right = predicate_elements(count, size, read(rhs));
  var result = elements_between(count, 0, 0);
  foreach (i from 0 to count / 2 - 1) {
    result[i] = left[2 * i + 1];
    result[count / 2 + i] = right[2 * i + 1]
  };
  write(dst, predicate_value(size, result))
}
