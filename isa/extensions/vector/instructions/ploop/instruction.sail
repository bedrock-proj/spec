val PLOOP : forall 'e, 'e in {8, 16, 32, 64}.
  (int('e), operand(64), operand(64), operand(PREDICATE_width), operand(64)) -> unit
function PLOOP(size, remaining, offset, predicate, target) = {
  let count = element_count(size);
  let left = as_unsigned(read(remaining));
  let first = as_unsigned(read(offset));
  if left == 0 then {
    set_next_pc(read(target));
    indirect_transfer()
  } else {
    if first >= count then raise_event(VECTOR_LOOP_OFFSET_OUT_OF_RANGE);
    let set = if left < count - first then left else count - first;
    write(predicate, predicate_value(size, elements_between(count, first, first + set)));
    write(remaining, integer_bits(left - set));
    write(offset, zeros())
  }
}
