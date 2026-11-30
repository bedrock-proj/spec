val PSLICE : forall 'e, 'e in {8, 16, 32, 64}.
  (int('e), operand(PREDICATE_width), operand(64), operand(PREDICATE_width)) -> unit
function PSLICE(size, src, count, dst) = {
  let elements = element_count(size);
  let first = predicate_elements(elements, size, read(dst));
  let second = predicate_elements(elements, size, read(src));
  let start = as_unsigned(read(count));
  var result = elements_between(elements, 0, 0);
  foreach (i from 0 to elements - 1) {
    let position = start + i;
    if position < elements then result[i] = first[position]
    else if position - elements < elements then result[i] = second[position - elements]
  };
  write(dst, predicate_value(size, result))
}
