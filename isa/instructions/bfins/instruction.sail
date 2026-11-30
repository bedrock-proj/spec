val BFINS : forall 'n, 'n in {8, 16, 32, 64}. (int('n), operand('n), operand('n), operand('n), operand('n)) -> unit
function BFINS(size, lsb, width, src, dst) = {
  let position = as_unsigned(read(lsb));
  let field_width = as_unsigned(read(width)) + 1;
  write(dst, bitfield_insert(read(dst), position, field_width, read(src)))
}
