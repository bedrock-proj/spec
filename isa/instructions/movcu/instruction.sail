val MOVCU : forall 'n, 'n in {8, 16, 32, 64}. (int('n), operand('n), operand('n)) -> unit
function MOVCU(size, src, dst) = {
  write_user(dst, read(src))
}
