val CLS : forall 'n, 'n in {8, 16, 32, 64}. (int('n), operand('n), operand('n)) -> unit
function CLS(size, src, dst) = {
  write(dst, integer_bits(leading_zeros(not(read(src)))))
}
