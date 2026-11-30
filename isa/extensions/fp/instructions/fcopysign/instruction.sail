val FCOPYSIGN : forall 'n, 'n in {32, 64}. (int('n), operand('n), operand('n), operand('n)) -> unit
function FCOPYSIGN(size, sign, magnitude, dst) = {
  write_fp(dst, fp_with_sign(read(magnitude), read(sign)))
}
