val VECADD : forall 'e, 'e in {8, 16, 32, 64}.
  (int('e), operand(64), operand(64)) -> unit
function VECADD(size, src, dst) = {
  write(dst, read(dst) + integer_bits(as_signed(read(src)) * element_count(size)))
}
