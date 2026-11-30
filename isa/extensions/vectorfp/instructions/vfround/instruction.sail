val VFROUND_IN_PLACE : forall 'e, 'e in {16, 32, 64}. (int('e), operand(PREDICATE_width), operand(VECTOR_width)) -> unit
function VFROUND_IN_PLACE(size, govern, dst) = {
  let count = element_count(size);
  let active = predicate_elements(count, size, read(govern));
  write_fp_elements(count, size, active, dst, element_integrals(FSTATUS_RM_NEAREST_EVEN, active, read_elements(count, size, active, dst)))
}

val VFROUND : forall 'e, 'e in {16, 32, 64}.
  (int('e), operand(PREDICATE_width), operand(VECTOR_width), operand(VECTOR_width)) -> unit
function VFROUND(size, govern, src, dst) = {
  let count = element_count(size);
  let active = predicate_elements(count, size, read(govern));
  write_fp_elements(count, size, active, dst, element_integrals(FSTATUS_RM_NEAREST_EVEN, active, read_elements(count, size, active, src)))
}
