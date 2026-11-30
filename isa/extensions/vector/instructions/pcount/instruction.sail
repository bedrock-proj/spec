val PCOUNT : forall 'e, 'e in {8, 16, 32, 64}.
  (int('e), operand(PREDICATE_width), operand(64)) -> unit
function PCOUNT(size, src, dst) = {
  let count = element_count(size);
  let elements = predicate_elements(count, size, read(src));
  var set : int = 0;
  foreach (i from 0 to count - 1) if elements[i] then set = set + 1;
  write(dst, integer_bits(set))
}
