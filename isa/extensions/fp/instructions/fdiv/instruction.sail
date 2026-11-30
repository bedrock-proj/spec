val FDIV : forall 'n, 'n in {32, 64}. (int('n), operand('n), operand('n)) -> unit
function FDIV(size, src, dst) = {
  write(dst, fp_divide(read(dst), read(src)))
}
