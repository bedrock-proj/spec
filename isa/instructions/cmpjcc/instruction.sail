val CMPJcc : forall 'n, 'n in {8, 16, 32, 64}. (int('n), CONDITION_CODE, operand('n), operand('n), bits(64)) -> unit
function CMPJcc(size, cc, rhs, lhs, target) = {
  let difference = integer_subtract(read(lhs), read(rhs), 0b0);
  if condition_test(cc, difference.Z, difference.N, difference.C, difference.V) then
    set_next_pc(PC + target)
}
