val VFDUP : forall 'e, 'e in {16, 32, 64}. (int('e), operand('e), operand(VECTOR_width)) -> unit
function VFDUP(size, src, dst) = {
  let count = element_count(size);
  var elements = vector_elements(count, size, zeros());
  let value : bits('e) = read(src);
  foreach (index from 0 to count - 1) elements[index] = value;
  write(dst, vector_value(elements))
}
