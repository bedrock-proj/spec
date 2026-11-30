val VSLICE : forall 'e, 'e in {8, 16, 32, 64}.
  (int('e), operand(PREDICATE_width), operand(VECTOR_width), operand(64), operand(VECTOR_width)) -> unit
function VSLICE(size, govern, src, count, dst) = {
  let elements = element_count(size);
  let active = predicate_elements(elements, size, read(govern));
  let first = vector_elements(elements, size, read(dst));
  let second = vector_elements(elements, size, read(src));
  let start = as_unsigned(read(count));
  var result = first;
  foreach (i from 0 to elements - 1) if active[i] then {
    let position = start + i;
    result[i] = if position < elements then first[position]
      else if position - elements < elements then second[position - elements] else zeros()
  };
  write(dst, vector_value(result))
}
