val FINT : forall 'n, 'n in {32, 64}. (int('n), operand('n), operand('n)) -> unit
function FINT(size, src, dst) = {
  write_fp(dst, fp_round_integral(read(src)))
}
