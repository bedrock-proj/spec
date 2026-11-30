val ROR : forall 'n, 'n in {8, 16, 32, 64}. (int('n), operand('n), operand('n)) -> unit
function ROR(size, src, dst) = {
  let value = read_for_update(dst);
  let count = as_unsigned(read(src)) % size;
  write(dst, shift_right(value, count) | shift_left(value, size - count))
}
