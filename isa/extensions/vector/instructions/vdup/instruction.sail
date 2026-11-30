val VDUP : forall 'e, 'e in {8, 16, 32, 64}.
  (int('e), operand('e), operand(VECTOR_width)) -> unit
function VDUP(size, src, dst) = {
  let count = element_count(size);
  let value = read(src);
  var elements = vector_elements(count, size, zeros());
  foreach (i from 0 to count - 1) elements[i] = value;
  write(dst, vector_value(elements))
}
