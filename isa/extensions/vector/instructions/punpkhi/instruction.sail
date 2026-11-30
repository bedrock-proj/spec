val PUNPKHI : forall 'e, 'e in {8, 16, 32, 64}.
  (int('e), operand(PREDICATE_width), operand(PREDICATE_width)) -> unit
function PUNPKHI(size, src, dst) = {
  let count = element_count(size);
  let source = predicate_elements(count, size, read(src));
  let double : {16, 32, 64} = if size == 8 then 16 else if size == 16 then 32 else 64;
  let narrow = element_count(double);
  var result = elements_between(narrow, 0, 0);
  foreach (i from 0 to narrow - 1) if narrow + i < count then result[i] = source[narrow + i];
  write(dst, predicate_value(double, result))
}
