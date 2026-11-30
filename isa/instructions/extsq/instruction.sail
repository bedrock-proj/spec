val EXTSQ : forall 'n, 'n in {8, 16, 32}. (int('n), operand('n), operand(64)) -> unit
function EXTSQ(size, src, dst) = {
  write(dst, sign_extend(read(src)))
}
