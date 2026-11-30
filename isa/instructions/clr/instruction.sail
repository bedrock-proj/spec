val CLR : forall 'n, 'n in {8, 16, 32, 64}. (int('n), operand('n)) -> unit
function CLR(size, dst) = {
  write(dst, zeros())
}
