val AND : forall 'n, 'n in {8, 16, 32, 64}. (int('n), operand('n), operand('n)) -> unit
function AND(size, src, dst) = {
  write(dst, read_for_update(dst) & read(src))
}
