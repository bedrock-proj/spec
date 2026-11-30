val VFEXTRACT : forall 'e, 'e in {16, 32, 64}. (int('e), operand(VECTOR_width), operand(64), operand('e)) -> unit
function VFEXTRACT(size, src, index, dst) = {
  let count = element_count(size);
  let selected = as_unsigned(read(index) : bits(64));
  if selected < count then write(dst, vector_elements(count, size, read(src))[selected])
  else raise_event(VECTOR_ELEMENT_INDEX_OUT_OF_RANGE)
}
