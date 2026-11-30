val MULHSU : (operand(64), operand(64)) -> unit
function MULHSU(src, dst) = {
  let product : bits(128) = integer_bits(as_signed(read(dst)) * as_unsigned(read(src)));
  write(dst, product[127 .. 64])
}
