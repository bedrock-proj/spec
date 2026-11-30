val VPERM : forall 'e, 'e in {8, 16, 32, 64}.
  (int('e), operand(PREDICATE_width), operand(VECTOR_width), operand(VECTOR_width)) -> unit
function VPERM(size, govern, src, dst) = {
  let count = element_count(size);
  let active = predicate_elements(count, size, read(govern));
  let indices = vector_elements(count, size, read(src));
  let old = vector_elements(count, size, read(dst));
  var result = old;
  foreach (i from 0 to count - 1) if active[i] then {
    let selected = as_unsigned(indices[i]);
    result[i] = if selected < count then old[selected] else zeros()
  };
  write(dst, vector_value(result))
}
