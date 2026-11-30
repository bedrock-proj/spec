val MSUB : forall 'n, 'n in {8, 16, 32, 64}. (int('n), operand('n), operand('n), operand('n)) -> unit
function MSUB(size, lhs, rhs, dst) = {
  let product = as_unsigned(read(lhs)) * as_unsigned(read(rhs));
  write(dst, integer_bits(as_unsigned(read(dst)) - product))
}
