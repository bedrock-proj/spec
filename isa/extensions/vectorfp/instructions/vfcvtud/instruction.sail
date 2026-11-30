val VFCVTUD : forall 'm, 'm in {8, 16, 32, 64}.
  (int('m), operand(PREDICATE_width), operand(VECTOR_width), operand(VECTOR_width)) -> unit
function VFCVTUD(size, govern, src, dst) = {
  let count = element_count(64);
  let active = predicate_elements(count, 64, read(govern));
  let sources = read_elements(count, 64, active, src);
  let destinations = read_elements(count, 64, active, dst);
  write_fp_elements(count, 64, active, dst, integer_conversions(64, size, false, active, sources, destinations))
}
