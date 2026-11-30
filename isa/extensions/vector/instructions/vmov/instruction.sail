val VMOV_UNPREDICATED : (operand(VECTOR_width), operand(VECTOR_width)) -> unit
function VMOV_UNPREDICATED(src, dst) = {
  write(dst, vlen_value(read(src)))
}

val VMOV : forall 'e, 'e in {8, 16, 32, 64}.
  (int('e), operand(PREDICATE_width), operand(VECTOR_width), operand(VECTOR_width)) -> unit
function VMOV(size, govern, src, dst) = {
  let count = element_count(size);
  let active = predicate_elements(count, size, read(govern));
  write_elements(count, size, active, dst, read_elements(count, size, active, src))
}
