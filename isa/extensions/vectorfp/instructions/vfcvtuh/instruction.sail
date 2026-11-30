val VFCVTUH : forall 'm, 'm in {8, 16, 32, 64}.
  (int('m), operand(PREDICATE_width), operand(VECTOR_width), operand(VECTOR_width)) -> unit
function VFCVTUH(size, govern, src, dst) = {
  let container = conversion_container(size, 16);
  let count = element_count(container);
  let active = predicate_elements(count, container, read(govern));
  let sources = read_elements(count, container, active, src);
  let destinations = read_elements(count, container, active, dst);
  write_fp_elements(count, container, active, dst, integer_conversions(16, size, false, active, sources, destinations))
}
