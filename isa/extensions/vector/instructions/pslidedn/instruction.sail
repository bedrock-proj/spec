val PSLIDEDN : forall 'e, 'e in {8, 16, 32, 64}.
  (int('e), operand(64), operand(PREDICATE_width)) -> unit
function PSLIDEDN(size, count, dst) = {
  let elements = element_count(size);
  let old = predicate_elements(elements, size, read(dst));
  let shift = as_unsigned(read(count));
  var result = elements_between(elements, 0, 0);
  foreach (i from 0 to elements - 1) if i + shift < elements then result[i] = old[i + shift];
  write(dst, predicate_value(size, result))
}
