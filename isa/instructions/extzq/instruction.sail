val EXTZQ : forall 'n, 'n in {8, 16, 32}. (int('n), operand('n), operand(64)) -> unit
function EXTZQ(size, src, dst) = {
  write(dst, zero_extend(read(src)))
}
