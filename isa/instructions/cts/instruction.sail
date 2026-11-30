val CTS : forall 'n, 'n in {8, 16, 32, 64}. (int('n), operand('n), operand('n)) -> unit
function CTS(size, src, dst) = {
  write(dst, integer_bits(trailing_zeros(not(read(src)))))
}
