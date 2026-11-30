val MODS : forall 'n, 'n in {8, 16, 32, 64}. (int('n), operand('n), operand('n)) -> unit
function MODS(size, src, dst) = {
  let divisor = as_signed(read(src));
  let dividend = as_signed(read(dst));
  if divisor == 0 then raise_event(DIVIDE_BY_ZERO);
  if dividend == signed_minimum(size) & divisor == 0 - 1 then raise_event(SIGNED_DIVIDE_OVERFLOW);
  let q = truncated_quotient(dividend, divisor);
  write_sign_extended(dst, integer_bits(dividend - q * divisor))
}
