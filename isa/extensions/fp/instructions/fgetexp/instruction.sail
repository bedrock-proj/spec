val FGETEXP : forall 'n, 'n in {32, 64}. (int('n), operand('n), operand('n)) -> unit
function FGETEXP(size, src, dst) = {
  write_fp(dst, fp_exponent(read(src)))
}
