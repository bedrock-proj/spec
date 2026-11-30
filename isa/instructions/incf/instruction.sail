val INCF : forall 'n, 'n in {8, 16, 32, 64}. (int('n), operand('n)) -> unit
function INCF(size, dst) = {
  let sum = integer_add(read(dst), integer_bits(1), 0b0);
  write(dst, sum.value);
  write_flags_INCF(sum.Z, sum.N, sum.C, sum.V)
}
