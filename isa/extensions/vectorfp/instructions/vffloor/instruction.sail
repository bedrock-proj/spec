val VFFLOOR_IN_PLACE : forall 'e, 'e in {16, 32, 64}. (int('e), operand(PREDICATE_width), operand(VECTOR_width)) -> unit
function VFFLOOR_IN_PLACE(size, govern, dst) = {
  let count = element_count(size);
  let active = predicate_elements(count, size, read(govern));
  write_fp_elements(count, size, active, dst, element_integrals(FSTATUS_RM_TOWARD_NEGATIVE, active, read_elements(count, size, active, dst)))
}

val VFFLOOR : forall 'e, 'e in {16, 32, 64}.
  (int('e), operand(PREDICATE_width), operand(VECTOR_width), operand(VECTOR_width)) -> unit
function VFFLOOR(size, govern, src, dst) = {
  let count = element_count(size);
  let active = predicate_elements(count, size, read(govern));
  write_fp_elements(count, size, active, dst, element_integrals(FSTATUS_RM_TOWARD_NEGATIVE, active, read_elements(count, size, active, src)))
}
