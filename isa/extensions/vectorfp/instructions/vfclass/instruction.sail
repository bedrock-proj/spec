val VFCLASS_IN_PLACE : forall 'e, 'e in {16, 32, 64}. (int('e), operand(PREDICATE_width), operand(VECTOR_width)) -> unit
function VFCLASS_IN_PLACE(size, govern, dst) = {
  let count = element_count(size);
  let active = predicate_elements(count, size, read(govern));
  write_elements(count, size, active, dst, element_class_bitmaps(active, read_elements(count, size, active, dst)))
}

val VFCLASS : forall 'e, 'e in {16, 32, 64}.
  (int('e), operand(PREDICATE_width), operand(VECTOR_width), operand(VECTOR_width)) -> unit
function VFCLASS(size, govern, src, dst) = {
  let count = element_count(size);
  let active = predicate_elements(count, size, read(govern));
  write_elements(count, size, active, dst, element_class_bitmaps(active, read_elements(count, size, active, src)))
}
