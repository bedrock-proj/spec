val FMIN : forall 'n, 'n in {32, 64}. (int('n), operand('n), operand('n)) -> unit
function FMIN(size, src, dst) = {
  write(dst, fp_minimum(read(dst), read(src)))
}
