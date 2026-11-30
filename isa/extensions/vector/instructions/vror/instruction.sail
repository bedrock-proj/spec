val VROR : forall 'e, 'e in {8, 16, 32, 64}.
  (int('e), operand(PREDICATE_width), operand(VECTOR_width), operand(VECTOR_width)) -> unit
function VROR(size, govern, count, dst) = {
  let elements = element_count(size);
  let active = predicate_elements(elements, size, read(govern));
  let first = read_elements(elements, size, active, dst);
  let counts = read_counts(elements, size, active, count);
  var result = first;
  foreach (i from 0 to elements - 1) if active[i] then {
    let amount = as_unsigned(counts[i][5 .. 0]) % size;
    result[i] = shift_right(first[i], amount) | shift_left(first[i], (size - amount) % size)
  };
  write_elements(elements, size, active, dst, result)
}
