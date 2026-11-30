val SAR : forall 'n, 'n in {8, 16, 32, 64}. (int('n), operand('n), operand('n)) -> unit
function SAR(size, src, dst) = {
  write_sign_extended(dst, shift_right_arithmetic(read_for_update(dst), as_unsigned(read(src)) % size))
}
