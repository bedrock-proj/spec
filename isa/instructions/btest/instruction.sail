val BTEST : (operand(64), operand(64)) -> unit
function BTEST(bit, value) = {
  let index = as_unsigned(read(bit)[5 .. 0]);
  let selected = [read(value)[index]];
  write_flags_BTEST(not(selected));
  let observed : bits(8) = zero_extend(selected);
  repeat_observe(observed)
}
