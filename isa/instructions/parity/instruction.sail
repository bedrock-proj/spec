val PARITY : forall 'n, 'n in {8, 16, 32, 64}. (int('n), operand('n), operand('n)) -> unit
function PARITY(size, src, dst) = {
  let value = read(src);
  var count : int = 0;
  foreach (i from 0 to size - 1) if value[i] == bitone then count = count + 1;
  write(dst, integer_bits(count % 2))
}
