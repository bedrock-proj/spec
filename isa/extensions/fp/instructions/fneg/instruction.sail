val FNEG : forall 'n, 'n in {32, 64}. (int('n), operand('n), operand('n)) -> unit
function FNEG(size, src, dst) = {
  write_fp(dst, fp_negate(read(src)))
}
