val VEXTRACT : forall 'e, 'e in {8, 16, 32, 64}.
  (int('e), operand(VECTOR_width), operand(64), operand(64)) -> unit
function VEXTRACT(size, src, index, dst) = {
  let count = element_count(size);
  let position = as_unsigned(read(index));
  if position < count then write(dst, zero_extend(vector_elements(count, size, read(src))[position]))
  else raise_event(VECTOR_ELEMENT_INDEX_OUT_OF_RANGE)
}
