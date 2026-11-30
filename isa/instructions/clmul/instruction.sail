val CLMUL : forall 'n, 'n in {8, 16, 32, 64}. (int('n), operand('n), operand('n)) -> unit
function CLMUL(size, src, dst) = {
  let multiplier = read(src);
  let multiplicand : bits(2 * 'n) = zero_extend(read(dst));
  var product : bits(2 * 'n) = zeros();
  foreach (i from 0 to size - 1) {
    if multiplier[i] == bitone then product = product ^ shift_left(multiplicand, i)
  };
  write(dst, product[size - 1 .. 0])
}
