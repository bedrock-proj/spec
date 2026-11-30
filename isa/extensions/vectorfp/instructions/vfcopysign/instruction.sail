val VFCOPYSIGN : forall 'e, 'e in {16, 32, 64}.
  (int('e), operand(PREDICATE_width), operand(VECTOR_width), operand(VECTOR_width)) -> unit
function VFCOPYSIGN(size, govern, src, dst) = {
  let count = element_count(size);
  let active = predicate_elements(count, size, read(govern));
  let magnitudes = read_elements(count, size, active, dst);
  let signs = read_elements(count, size, active, src);
  write_elements(count, size, active, dst, element_copied_signs(active, magnitudes, signs))
}
