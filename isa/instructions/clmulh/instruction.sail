val CLMULH : (operand(64), operand(64)) -> unit
function CLMULH(src, dst) = {
  let multiplier = read(src);
  let multiplicand : bits(128) = zero_extend(read(dst));
  var product : bits(128) = zeros();
  foreach (i from 0 to 63) {
    if multiplier[i] == bitone then product = product ^ shift_left(multiplicand, i)
  };
  write(dst, product[127 .. 64])
}
