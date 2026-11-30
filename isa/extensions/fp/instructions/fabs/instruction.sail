val FABS : forall 'n, 'n in {32, 64}. (int('n), operand('n), operand('n)) -> unit
function FABS(size, src, dst) = {
  write_fp(dst, fp_absolute(read(src)))
}
