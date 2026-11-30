val VINDEX : forall 'e, 'e in {8, 16, 32, 64}.
  (int('e), operand(VECTOR_width)) -> unit
function VINDEX(size, dst) = {
  let count = element_count(size);
  var elements = vector_elements(count, size, zeros());
  foreach (i from 0 to count - 1) elements[i] = integer_bits(i);
  write(dst, vector_value(elements))
}
