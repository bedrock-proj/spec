val DIVMODS : forall 'n, 'n in {8, 16, 32, 64}. (int('n), operand('n), operand('n), operand('n)) -> unit
function DIVMODS(size, src, quotient, remainder) = {
  let divisor = signed(read(src));
  let dividend = signed(read(quotient));
  if divisor == 0 then raise_event(DIVIDE_BY_ZERO);
  if dividend == 0 - pow2(size - 1) & divisor == 0 - 1 then raise_event(SIGNED_DIVIDE_OVERFLOW);
  let q = tdiv_int(dividend, divisor);
  write_sign_extended(quotient, get_slice_int(size, q, 0));
  write_sign_extended(remainder, get_slice_int(size, dividend - q * divisor, 0))
}
