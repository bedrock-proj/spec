val VEXTSL : forall 'e, 'e in {8, 16, 32, 64}.
  (int('e), operand(PREDICATE_width), operand(VECTOR_width), operand(VECTOR_width)) -> unit
function VEXTSL(size, govern, src, dst) = {
  let count = element_count(32);
  let active = predicate_elements(count, 32, read(govern));
  let sources = vector_elements(count, 32, read(src));
  var result = vector_elements(count, 32, read(dst));
  foreach (i from 0 to count - 1) if active[i] then result[i] = get_slice_int(32, as_signed(sail_mask(size, sources[i])), 0);
  write(dst, vector_value(result))
}
