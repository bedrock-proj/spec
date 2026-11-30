val FCVTS_FROM_FLOAT : forall 'n, 'n in {16, 64}. (int('n), operand('n), operand(32)) -> unit
function FCVTS_FROM_FLOAT(size, src, dst) = {
  write_fp(dst, fp_convert(32, read(src)))
}

val FCVTS_TO_FLOAT : forall 'n, 'n in {16, 64}. (int('n), operand(32), operand('n)) -> unit
function FCVTS_TO_FLOAT(size, src, dst) = {
  write_fp(dst, fp_convert(size, read(src)))
}

val FCVTS_FROM_INTEGER : forall 'n, 'n in {8, 16, 32, 64}. (int('n), operand('n), operand(32)) -> unit
function FCVTS_FROM_INTEGER(size, src, dst) = {
  write_fp(dst, fp_from_integer(32, as_signed(read(src))))
}

val FCVTS_TO_INTEGER : forall 'n, 'n in {8, 16, 32, 64}. (int('n), operand(32), operand('n)) -> unit
function FCVTS_TO_INTEGER(size, src, dst) = {
  write_fp_sign_extended(dst, fp_to_signed(size, read(src)))
}
