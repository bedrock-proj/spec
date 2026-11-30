val NOT : forall 'n, 'n in {8, 16, 32, 64}. (int('n), operand('n)) -> unit
function NOT(size, dst) = {
  write(dst, not(read_for_update(dst)))
}
