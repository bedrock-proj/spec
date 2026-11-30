val NEG : forall 'n, 'n in {8, 16, 32, 64}. (int('n), operand('n)) -> unit
function NEG(size, dst) = {
  write(dst, zeros() - read_for_update(dst))
}
