val FADD : forall 'n, 'n in {32, 64}. (int('n), operand('n), operand('n)) -> unit
function FADD(size, src, dst) = {
  write(dst, fp_add(read(dst), read(src)))
}
