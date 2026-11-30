val VFCVTD : forall 'm, 'm in {16, 32, 64}.
  (int('m), operand(PREDICATE_width), operand(VECTOR_width), operand(VECTOR_width)) -> unit
function VFCVTD(size, govern, src, dst) = {
  let count = element_count(64);
  let active = predicate_elements(count, 64, read(govern));
  let sources = read_elements(count, 64, active, src);
  let destinations = read_elements(count, 64, active, dst);
  write_fp_elements(count, 64, active, dst, float_conversions(64, size, active, sources, destinations))
}

val VFCVTD_FROM_INTEGER : forall 'm, 'm in {8, 16, 32, 64}.
  (int('m), operand(PREDICATE_width), operand(VECTOR_width), operand(VECTOR_width)) -> unit
function VFCVTD_FROM_INTEGER(size, govern, src, dst) = {
  let count = element_count(64);
  let active = predicate_elements(count, 64, read(govern));
  let sources = read_elements(count, 64, active, src);
  let destinations = read_elements(count, 64, active, dst);
  write_fp_elements(count, 64, active, dst, integer_conversions(64, size, true, active, sources, destinations))
}
