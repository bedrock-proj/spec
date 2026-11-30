val FBNDXX : forall 'n, 'n in {32, 64}. (int('n), operand('n), operand('n), operand('n)) -> unit
function FBNDXX(size, lo, value, hi) = {
  let (low, high) = fp_compare_bounds(read(value), read(lo), read(hi));
  let outside = low == FP_UNORDERED | high == FP_UNORDERED | low != FP_GREATER | high != FP_LESS;
  write_flags_FBNDXX(if outside then 0b1 else 0b0)
}
