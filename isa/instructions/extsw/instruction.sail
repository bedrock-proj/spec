val EXTSW : forall 'n, 'n in {8}. (int('n), operand('n), operand(16)) -> unit
function EXTSW(size, src, dst) = {
  write(dst, sign_extend(read(src)))
}
