val FINTRZ : forall 'n, 'n in {32, 64}. (int('n), operand('n), operand('n)) -> unit
function FINTRZ(size, src, dst) = {
  write(dst, fp_round_integral_toward(FSTATUS_RM_TOWARD_ZERO, read(src)))
}
