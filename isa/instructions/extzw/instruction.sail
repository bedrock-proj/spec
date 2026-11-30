val EXTZW : forall 'n, 'n in {8}. (int('n), operand('n), operand(16)) -> unit
function EXTZW(size, src, dst) = {
  write(dst, zero_extend(read(src)))
}
