val SHR : forall 'n, 'n in {8, 16, 32, 64}. (int('n), operand('n), operand('n)) -> unit
function SHR(size, src, dst) = {
  write(dst, shift_right(read_for_update(dst), as_unsigned(read(src)) % size))
}
