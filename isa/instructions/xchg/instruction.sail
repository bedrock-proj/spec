val XCHG : forall 'n, 'n in {8, 16, 32, 64}. (int('n), operand('n), operand('n)) -> unit
function XCHG(size, first, second) = {
  write_together(first, read(second), second, read_for_update(first))
}
