val FMAX : forall 'n, 'n in {32, 64}. (int('n), operand('n), operand('n)) -> unit
function FMAX(size, src, dst) = {
  write_fp(dst, fp_maximum(read(dst), read(src)))
}
