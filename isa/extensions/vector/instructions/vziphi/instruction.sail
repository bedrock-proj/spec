val VZIPHI : forall 'e, 'e in {8, 16, 32, 64}.
  (int('e), operand(PREDICATE_width), operand(VECTOR_width), operand(VECTOR_width)) -> unit
function VZIPHI(size, govern, src, dst) = {
  let count = element_count(size);
  if count < 2 then raise_event(RESERVED_INSTRUCTION_ENCODING);
  let active = predicate_elements(count, size, read(govern));
  let first = vector_elements(count, size, read(dst));
  let second = vector_elements(count, size, read(src));
  var result = first;
  foreach (i from 0 to count / 2 - 1) {
    if active[2 * i] then result[2 * i] = first[count / 2 + i];
    if active[2 * i + 1] then result[2 * i + 1] = second[count / 2 + i]
  };
  write(dst, vector_value(result))
}
