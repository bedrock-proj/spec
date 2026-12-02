val VFSUB : forall 'e, 'e in {16, 32, 64}.
  (int('e), operand(PREDICATE_width), operand(VECTOR_width), operand(VECTOR_width)) -> unit
function VFSUB(size, govern, src, dst) = {
  let count = element_count(size);
  let active = predicate_elements(count, size, read(govern));
  let firsts = read_elements(count, size, active, dst);
  let seconds = read_elements(count, size, active, src);
  write_fp_elements(count, size, active, dst, element_differences(active, firsts, seconds))
}
