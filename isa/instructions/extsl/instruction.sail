val EXTSL : forall 'n, 'n in {8, 16}. (int('n), operand('n), operand(32)) -> unit
function EXTSL(size, src, dst) = {
  write(dst, sign_extend(read(src)))
}
