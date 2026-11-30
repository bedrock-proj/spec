val MULHU : (operand(64), operand(64)) -> unit
function MULHU(src, dst) = {
  let product : bits(128) = integer_bits(as_unsigned(read(dst)) * as_unsigned(read(src)));
  write(dst, product[127 .. 64])
}
