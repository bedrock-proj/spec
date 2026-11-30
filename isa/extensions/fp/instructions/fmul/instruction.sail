val FMUL : forall 'n, 'n in {32, 64}. (int('n), operand('n), operand('n)) -> unit
function FMUL(size, src, dst) = {
  write_fp(dst, fp_multiply(read(dst), read(src)))
}
