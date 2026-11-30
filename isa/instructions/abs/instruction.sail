val ABS : forall 'n, 'n in {8, 16, 32, 64}. (int('n), operand('n)) -> unit
function ABS(size, dst) = {
  let value = as_signed(read_for_update(dst));
  write_sign_extended(dst, integer_bits(if value < 0 then 0 - value else value))
}
