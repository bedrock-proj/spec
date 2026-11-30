val VINSERT : forall 'e, 'e in {8, 16, 32, 64}.
  (int('e), operand('e), operand(64), operand(VECTOR_width)) -> unit
function VINSERT(size, src, index, dst) = {
  let count = element_count(size);
  let position = as_unsigned(read(index));
  if position < count then {
    var elements = vector_elements(count, size, read(dst));
    elements[position] = read(src);
    write(dst, vector_value(elements))
  } else raise_event(VECTOR_ELEMENT_INDEX_OUT_OF_RANGE)
}
