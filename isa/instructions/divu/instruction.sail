val DIVU : forall 'n, 'n in {8, 16, 32, 64}. (int('n), operand('n), operand('n)) -> unit
function DIVU(size, src, dst) = {
  let divisor = as_unsigned(read(src));
  if divisor == 0 then raise_event(DIVIDE_BY_ZERO);
  write(dst, integer_bits(as_unsigned(read(dst)) / divisor))
}
