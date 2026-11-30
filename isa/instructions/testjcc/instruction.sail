val TESTJcc : forall 'n, 'n in {8, 16, 32, 64}. (int('n), CONDITION_CODE, operand('n), operand('n), bits(64)) -> unit
function TESTJcc(size, cc, rhs, lhs, target) = {
  let conjunction = integer_and(read(lhs), read(rhs));
  if condition_test(cc, conjunction.Z, conjunction.N, conjunction.C, conjunction.V) then
    set_next_pc(PC + target)
}
