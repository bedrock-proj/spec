val MOVUU : forall 'n, 'n in {8, 16, 32, 64}. (int('n), operand('n), operand('n)) -> unit
function MOVUU(size, src, dst) = {
  write_user(dst, read_user(src))
}
