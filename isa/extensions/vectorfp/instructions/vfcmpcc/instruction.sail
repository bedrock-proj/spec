val VFCMPcc : forall 'e, 'e in {16, 32, 64}.
  (int('e), FLOAT_CONDITION, operand(PREDICATE_width), operand(VECTOR_width), operand(VECTOR_width),
   operand(PREDICATE_width)) -> unit
function VFCMPcc(size, cc, govern, lhs, rhs, dst) = {
  let count = element_count(size);
  let active = predicate_elements(count, size, read(govern));
  let left = vector_elements(count, size, read(lhs));
  let right = read_elements(count, size, active, rhs);
  write_fp_predicate(size, dst, element_conditions(cc, active, left, right))
}
