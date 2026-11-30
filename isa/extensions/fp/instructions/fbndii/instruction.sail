val FBNDII : forall 'n, 'n in {32, 64}. (int('n), operand('n), operand('n), operand('n)) -> unit
function FBNDII(size, lo, value, hi) = {
  let (low, high) = fp_compare_bounds(read(value), read(lo), read(hi));
  let outside = low == FP_UNORDERED | high == FP_UNORDERED | low == FP_LESS | high == FP_GREATER;
  write_flags_FBNDII(if outside then 0b1 else 0b0)
}
