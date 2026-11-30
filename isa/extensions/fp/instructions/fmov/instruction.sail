val FMOV : forall 'n, 'n in {32, 64}. (int('n), operand('n), operand('n)) -> unit
function FMOV(size, src, dst) = {
  write_fp(dst, fp_copy(read(src)))
}
