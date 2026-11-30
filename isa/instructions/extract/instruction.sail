val EXTRACT : forall 'n, 'n in {8, 16, 32, 64}. (int('n), operand('n), operand('n), operand('n)) -> unit
function EXTRACT(size, count, high, dst) = {
  let shifted = shift_right(read(high) @ read(dst), as_unsigned(read(count)));
  write(dst, shifted[size - 1 .. 0])
}
