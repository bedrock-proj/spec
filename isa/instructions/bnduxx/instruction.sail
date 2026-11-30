val BNDUXX : forall 'n, 'n in {8, 16, 32, 64}. (int('n), operand('n), operand('n), operand('n)) -> unit
function BNDUXX(size, lo, value, hi) = {
  let checked = as_unsigned(read(value));
  let below = checked <= as_unsigned(read(lo));
  let above = checked >= as_unsigned(read(hi));
  let violation = if below | above then 0b1 else 0b0;
  write_flags_BNDUXX(violation);
  let observed : bits(8) = zero_extend(violation);
  repeat_observe(observed)
}
