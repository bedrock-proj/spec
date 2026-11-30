val PPACKLO : forall 'e, 'e in {8, 16, 32, 64}.
  (int('e), operand(PREDICATE_width), operand(PREDICATE_width)) -> unit
function PPACKLO(size, src, dst) = {
  let count = element_count(size);
  let source = predicate_elements(count, size, read(src));
  let half : {8, 16, 32} = if size == 64 then 32 else if size == 32 then 16 else 8;
  let wide = element_count(half);
  var result = elements_between(wide, 0, 0);
  foreach (i from 0 to wide - 1) if i < count then result[i] = source[i];
  write(dst, predicate_value(half, result))
}
