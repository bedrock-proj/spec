val VFINSERT : forall 'e, 'e in {16, 32, 64}. (int('e), operand('e), operand(64), operand(VECTOR_width)) -> unit
function VFINSERT(size, src, index, dst) = {
  let count = element_count(size);
  let selected = as_unsigned(read(index) : bits(64));
  if selected < count then {
    var elements = vector_elements(count, size, read(dst));
    elements[selected] = read(src);
    write(dst, vector_value(elements))
  } else raise_event(VECTOR_ELEMENT_INDEX_OUT_OF_RANGE)
}
