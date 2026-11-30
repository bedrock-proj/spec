val MOVNT : forall 'n, 'n in {8, 16, 32, 64}. (int('n), operand('n), operand('n)) -> unit
function MOVNT(size, src, dst) = {
  non_temporal(dst);
  write(dst, read(src))
}
