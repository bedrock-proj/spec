val BFINS : forall 'n, 'n in {8, 16, 32, 64}. (int('n), operand('n), operand('n), operand('n), operand('n)) -> unit
function BFINS(size, lsb, width, src, dst) = {
  write(dst, bitfield_insert(read(dst), as_unsigned(read(lsb)), as_unsigned(read(width)) + 1, read(src)))
}
