val ADC : forall 'n, 'n in {8, 16, 32, 64}. (int('n), operand('n), operand('n)) -> unit
function ADC(size, src, dst) = {
  let sum = integer_add(read_for_update(dst), read(src), FLAGS[C]);
  write(dst, sum.value);
  write_flags_ADC(sum.Z, sum.N, sum.C, sum.V)
}
