val VFNMSUB : forall 'e, 'e in {16, 32, 64}.
  (int('e), operand(PREDICATE_width), operand(VECTOR_width), operand(VECTOR_width), operand(VECTOR_width)) -> unit
function VFNMSUB(size, govern, lhs, rhs, dst) = {
  let count = element_count(size);
  let active = predicate_elements(count, size, read(govern));
  let addends = read_elements(count, size, active, dst);
  let firsts = read_elements(count, size, active, lhs);
  let seconds = read_elements(count, size, active, rhs);
  write_fp_elements(count, size, active, dst, element_fused(active, addends, firsts, seconds, true, false))
}
