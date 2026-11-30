val VECNT : forall 'e, 'e in {8, 16, 32, 64}.
  (int('e), operand(64)) -> unit
function VECNT(size, dst) = {
  write(dst, integer_bits(element_count(size)))
}
