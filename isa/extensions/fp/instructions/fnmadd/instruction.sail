val FNMADD : forall 'n, 'n in {32, 64}. (int('n), operand('n), operand('n), operand('n)) -> unit
function FNMADD(size, lhs, rhs, dst) = {
  write_fp(dst, fp_negated_multiply_add(read(dst), read(lhs), read(rhs)))
}
