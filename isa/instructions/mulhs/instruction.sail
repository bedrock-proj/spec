val MULHS : (operand(64), operand(64)) -> unit
function MULHS(src, dst) = {
  let product : bits(128) = integer_bits(as_signed(read(dst)) * as_signed(read(src)));
  write(dst, product[127 .. 64])
}
