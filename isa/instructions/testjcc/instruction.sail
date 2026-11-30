val TESTJcc : forall 'n, 'n in {8, 16, 32, 64}. (int('n), CONDITION_CODE, operand('n), operand('n), bits(64)) -> unit
function TESTJcc(size, cc, rhs, lhs, target) = {
  let conjunction = read(lhs) & read(rhs);
  let zero = if conjunction == zeros() then 0b1 else 0b0;
  if condition_test(cc, zero, [conjunction[size - 1]], 0b0, 0b0) then
    set_next_pc(PC + target)
}
