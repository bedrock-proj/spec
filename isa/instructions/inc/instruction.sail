val INC : forall 'n, 'n in {8, 16, 32, 64}. (int('n), operand('n)) -> unit
function INC(size, dst) = {
  write(dst, read_for_update(dst) + 1)
}
