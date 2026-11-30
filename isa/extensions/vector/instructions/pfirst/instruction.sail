val PFIRST : forall 'e, 'e in {8, 16, 32, 64}.
  (int('e), operand(PREDICATE_width), operand(64)) -> unit
function PFIRST(size, src, dst) = {
  let count = element_count(size);
  let elements = predicate_elements(count, size, read(src));
  var index : bits(64) = sail_ones(64);
  foreach (i from count - 1 downto 0) if elements[i] then index = integer_bits(i);
  write(dst, index)
}
