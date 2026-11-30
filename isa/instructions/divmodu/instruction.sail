val DIVMODU : forall 'n, 'n in {8, 16, 32, 64}. (int('n), operand('n), operand('n), operand('n)) -> unit
function DIVMODU(size, src, quotient, remainder) = {
  let divisor = as_unsigned(read(src));
  let dividend = as_unsigned(read(quotient));
  if divisor == 0 then raise_event(DIVIDE_BY_ZERO);
  write(quotient, integer_bits(dividend / divisor));
  write(remainder, integer_bits(dividend % divisor))
}
