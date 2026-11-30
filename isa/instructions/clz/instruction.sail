val CLZ : forall 'n, 'n in {8, 16, 32, 64}. (int('n), operand('n), operand('n)) -> unit
function CLZ(size, src, dst) = {
  write(dst, integer_bits(leading_zeros(read(src))))
}
