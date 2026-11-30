val FFLOOR : forall 'n, 'n in {32, 64}. (int('n), operand('n), operand('n)) -> unit
function FFLOOR(size, src, dst) = {
  write_fp(dst, fp_round_integral_toward(FSTATUS_RM_TOWARD_NEGATIVE, read(src)))
}
