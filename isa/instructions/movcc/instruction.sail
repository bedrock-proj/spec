val MOVcc : forall 'n, 'n in {8, 16, 32, 64}. (int('n), CONDITION_CODE, operand('n), operand('n)) -> unit
function MOVcc(size, cc, src, dst) = {
  if condition_holds(cc) then write(dst, read(src))
}
