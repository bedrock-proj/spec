val VMULHSU : forall 'e, 'e in {8, 16, 32, 64}.
  (int('e), operand(PREDICATE_width), operand(VECTOR_width), operand(VECTOR_width)) -> unit
function VMULHSU(size, govern, src, dst) = {
  let count = element_count(size);
  let active = predicate_elements(count, size, read(govern));
  let first = read_elements(count, size, active, dst);
  let second = read_elements(count, size, active, src);
  var result = first;
  foreach (i from 0 to count - 1) if active[i] then {
    let product : bits(2 * 'e) = integer_bits(as_signed(first[i]) * as_unsigned(second[i]));
    result[i] = product[2 * size - 1 .. size]
  };
  write_elements(count, size, active, dst, result)
}
