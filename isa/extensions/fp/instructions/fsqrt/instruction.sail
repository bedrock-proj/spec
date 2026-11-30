val FSQRT : forall 'n, 'n in {32, 64}. (int('n), operand('n), operand('n)) -> unit
function FSQRT(size, src, dst) = {
  write_fp(dst, fp_sqrt(read(src)))
}
