val VSLIDEDN : forall 'e, 'e in {8, 16, 32, 64}.
  (int('e), operand(PREDICATE_width), operand(64), operand(VECTOR_width)) -> unit
function VSLIDEDN(size, govern, count, dst) = {
  let elements = element_count(size);
  let active = predicate_elements(elements, size, read(govern));
  let old = vector_elements(elements, size, read(dst));
  let shift = as_unsigned(read(count));
  var result = old;
  foreach (i from 0 to elements - 1)
    if active[i] then result[i] = if i + shift < elements then old[i + shift] else zeros();
  write(dst, vector_value(result))
}
