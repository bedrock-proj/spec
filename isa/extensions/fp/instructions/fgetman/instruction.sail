val FGETMAN : forall 'n, 'n in {32, 64}. (int('n), operand('n), operand('n)) -> unit
function FGETMAN(size, src, dst) = {
  write_fp(dst, fp_significand(read(src)))
}
