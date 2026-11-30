val CMP : forall 'n, 'n in {8, 16, 32, 64}. (int('n), operand('n), operand('n)) -> unit
function CMP(size, rhs, lhs) = {
  let subtrahend = read(rhs);
  let difference = integer_subtract(read(lhs), subtrahend, 0b0);
  write_flags_CMP(difference.Z, difference.N, difference.C, difference.V);
  repeat_observe(difference.value)
}
