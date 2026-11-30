val EXTZL : forall 'n, 'n in {8, 16}. (int('n), operand('n), operand(32)) -> unit
function EXTZL(size, src, dst) = {
  write(dst, zero_extend(read(src)))
}
