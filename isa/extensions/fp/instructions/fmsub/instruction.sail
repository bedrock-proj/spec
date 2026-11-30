val FMSUB : forall 'n, 'n in {32, 64}. (int('n), operand('n), operand('n), operand('n)) -> unit
function FMSUB(size, lhs, rhs, dst) = {
  write_fp(dst, fp_multiply_subtract(read(dst), read(lhs), read(rhs)))
}
