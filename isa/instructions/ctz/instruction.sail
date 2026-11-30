val CTZ : forall 'n, 'n in {8, 16, 32, 64}. (int('n), operand('n), operand('n)) -> unit
function CTZ(size, src, dst) = {
  write(dst, integer_bits(trailing_zeros(read(src))))
}
