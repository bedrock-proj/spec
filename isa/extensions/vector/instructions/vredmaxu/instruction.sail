val VREDMAXU : forall 'e, 'e in {8, 16, 32, 64}.
  (int('e), operand(PREDICATE_width), operand(VECTOR_width), operand(64)) -> unit
function VREDMAXU(size, govern, src, dst) = {
  let count = element_count(size);
  let active = predicate_elements(count, size, read(govern));
  let elements = read_elements(count, size, active, src);
  var result : bits('e) = sail_zeros(size);
  foreach (i from 0 to count - 1) if active[i] then result = if as_unsigned(elements[i]) > as_unsigned(result) then elements[i] else result;
  write(dst, zero_extend(result))
}
