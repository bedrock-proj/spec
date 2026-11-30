val DECF : forall 'n, 'n in {8, 16, 32, 64}. (int('n), operand('n)) -> unit
function DECF(size, dst) = {
  let difference = integer_subtract(read(dst), integer_bits(1), 0b0);
  write(dst, difference.value);
  write_flags_DECF(difference.Z, difference.N, difference.C, difference.V)
}
