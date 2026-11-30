val BNDSII : forall 'n, 'n in {8, 16, 32, 64}. (int('n), operand('n), operand('n), operand('n)) -> unit
function BNDSII(size, lo, value, hi) = {
  let checked = as_signed(read(value));
  let violation = if checked < as_signed(read(lo)) | checked > as_signed(read(hi)) then 0b1 else 0b0;
  write_flags_BNDSII(violation);
  let observed : bits(8) = zero_extend(violation);
  repeat_observe(observed)
}
