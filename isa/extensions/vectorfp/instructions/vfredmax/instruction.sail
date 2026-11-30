val VFREDMAX : forall 'e, 'e in {16, 32, 64}.
  (int('e), operand(PREDICATE_width), operand(VECTOR_width), operand('e)) -> unit
function VFREDMAX(size, govern, src, dst) = {
  let count = element_count(size);
  let active = predicate_elements(count, size, read(govern));
  write_fp(dst, ordered_maximum(active, read_elements(count, size, active, src)))
}
