val REVBYTE : forall 'n, 'n in {16, 32, 64}. (int('n), operand('n)) -> unit
function REVBYTE(size, dst) = {
  write(dst, reverse_bytes(read_for_update(dst)))
}
