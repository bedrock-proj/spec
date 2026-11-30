val BCHG : (operand(64), operand(64)) -> unit
function BCHG(bit, dst) = {
  let index = as_unsigned(read(bit)[5 .. 0]);
  let value = read_for_update(dst);
  let old = [value[index]];
  write(dst, [value with index = not(old)[0]]);
  write_flags_BCHG(not(old));
  let observed : bits(8) = zero_extend(old);
  repeat_observe(observed)
}
