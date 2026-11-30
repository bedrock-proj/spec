val VTRUNCW : forall 'e, 'e in {8, 16, 32, 64}.
  (int('e), operand(PREDICATE_width), operand(VECTOR_width), operand(VECTOR_width)) -> unit
function VTRUNCW(size, govern, src, dst) = {
  let count = element_count(size);
  let active = predicate_elements(count, size, read(govern));
  let sources = vector_elements(count, size, read(src));
  var result = vector_elements(count, size, read(dst));
  let low : bits('e) = sail_mask(size, sail_ones(16));
  foreach (i from 0 to count - 1)
    if active[i] then result[i] = (result[i] & not(low)) | (sources[i] & low);
  write(dst, vector_value(result))
}
