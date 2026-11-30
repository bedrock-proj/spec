val BFEXTU : forall 'n, 'n in {8, 16, 32, 64}. (int('n), operand('n), operand('n), operand('n), operand('n)) -> unit
function BFEXTU(size, lsb, width, src, dst) = {
  write(dst, bitfield_unsigned(read(src), unsigned(read(lsb)), unsigned(read(width)) + 1))
}
