val PPERM : forall 'e, 'e in {8, 16, 32, 64}.
  (int('e), operand(VECTOR_width), operand(PREDICATE_width)) -> unit
function PPERM(size, index, dst) = {
  let count = element_count(size);
  let old = predicate_elements(count, size, read(dst));
  let indices = vector_elements(count, size, read(index));
  var result = old;
  foreach (i from 0 to count - 1) {
    let selected = as_unsigned(indices[i]);
    result[i] = if selected < count then old[selected] else false
  };
  write(dst, predicate_value(size, result))
}
