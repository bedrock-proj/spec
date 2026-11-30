val VFCVTUQ : forall 'm, 'm in {16, 32, 64}.
  (int('m), operand(PREDICATE_width), operand(VECTOR_width), operand(VECTOR_width)) -> unit
function VFCVTUQ(size, govern, src, dst) = {
  let container = conversion_container(size, 64);
  let count = element_count(container);
  let active = predicate_elements(count, container, read(govern));
  let sources = read_elements(count, container, active, src);
  let destinations = read_elements(count, container, active, dst);
  let results = to_integer_conversions(64, size, false, active, sources, destinations);
  write_fp_elements(count, container, active, dst, results)
}
