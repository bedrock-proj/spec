val TEST : forall 'n, 'n in {8, 16, 32, 64}. (int('n), operand('n), operand('n)) -> unit
function TEST(size, rhs, lhs) = {
  let mask = read(rhs);
  let conjunction = integer_and(read(lhs), mask);
  write_flags_TEST(conjunction.Z, conjunction.N);
  repeat_observe(conjunction.value)
}
