val FROUND : forall 'n, 'n in {32, 64}. (int('n), operand('n), operand('n)) -> unit
function FROUND(size, src, dst) = {
  write_fp(dst, fp_round_integral_toward(FSTATUS_RM_NEAREST_EVEN, read(src)))
}
