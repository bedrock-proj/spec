val FSUB : forall 'n, 'n in {32, 64}. (int('n), operand('n), operand('n)) -> unit
function FSUB(size, src, dst) = {
  write(dst, fp_subtract(read(dst), read(src)))
}
