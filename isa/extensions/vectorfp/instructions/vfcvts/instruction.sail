val VFCVTS : forall 'm, 'm in {16, 32, 64}.
  (int('m), operand(PREDICATE_width), operand(VECTOR_width), operand(VECTOR_width)) -> unit
function VFCVTS(size, govern, src, dst) = {
  let container = conversion_container(size, 32);
  let count = element_count(container);
  let active = predicate_elements(count, container, read(govern));
  let sources = read_elements(count, container, active, src);
  let destinations = read_elements(count, container, active, dst);
  write_fp_elements(count, container, active, dst, float_conversions(32, size, active, sources, destinations))
}

val VFCVTS_FROM_INTEGER : forall 'm, 'm in {8, 16, 32, 64}.
  (int('m), operand(PREDICATE_width), operand(VECTOR_width), operand(VECTOR_width)) -> unit
function VFCVTS_FROM_INTEGER(size, govern, src, dst) = {
  let container = conversion_container(size, 32);
  let count = element_count(container);
  let active = predicate_elements(count, container, read(govern));
  let sources = read_elements(count, container, active, src);
  let destinations = read_elements(count, container, active, dst);
  write_fp_elements(count, container, active, dst, integer_conversions(32, size, true, active, sources, destinations))
}
