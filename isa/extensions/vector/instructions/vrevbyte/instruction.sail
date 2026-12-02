val VREVBYTE_IN_PLACE : forall 'e, 'e in {8, 16, 32, 64}.
  (int('e), operand(PREDICATE_width), operand(VECTOR_width)) -> unit
function VREVBYTE_IN_PLACE(size, govern, dst) = {
  assert(size != 8, "the forms of VREVBYTE allow only the sizes W, L and Q");
  let count = element_count(size);
  let active = predicate_elements(count, size, read(govern));
  let elements = read_elements(count, size, active, dst);
  var result = elements;
  foreach (i from 0 to count - 1) if active[i] then result[i] = reverse_bytes(elements[i]);
  write_elements(count, size, active, dst, result)
}

val VREVBYTE : forall 'e, 'e in {8, 16, 32, 64}.
  (int('e), operand(PREDICATE_width), operand(VECTOR_width), operand(VECTOR_width)) -> unit
function VREVBYTE(size, govern, src, dst) = {
  assert(size != 8, "the forms of VREVBYTE allow only the sizes W, L and Q");
  let count = element_count(size);
  let active = predicate_elements(count, size, read(govern));
  let elements = read_elements(count, size, active, src);
  var result = elements;
  foreach (i from 0 to count - 1) if active[i] then result[i] = reverse_bytes(elements[i]);
  write_elements(count, size, active, dst, result)
}
