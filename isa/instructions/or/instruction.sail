val OR : forall 'n, 'n in {8, 16, 32, 64}. (int('n), operand('n), operand('n)) -> unit
function OR(size, src, dst) = {
  write(dst, read_for_update(dst) | read(src))
}
