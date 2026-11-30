val FSCALE : forall 'n, 'n in {32, 64}. (int('n), operand('n), operand('n)) -> unit
function FSCALE(size, src, dst) = {
  write_fp(dst, fp_scale(read(dst), read(src)))
}
