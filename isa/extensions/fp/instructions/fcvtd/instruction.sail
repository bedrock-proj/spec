val FCVTD_FROM_FLOAT : forall 'n, 'n in {16, 32}. (int('n), operand('n), operand(64)) -> unit
function FCVTD_FROM_FLOAT(size, src, dst) = {
  write_fp(dst, fp_convert(64, read(src)))
}

val FCVTD_TO_FLOAT : forall 'n, 'n in {16, 32}. (int('n), operand(64), operand('n)) -> unit
function FCVTD_TO_FLOAT(size, src, dst) = {
  write_fp(dst, fp_convert(size, read(src)))
}

val FCVTD_FROM_INTEGER : forall 'n, 'n in {8, 16, 32, 64}. (int('n), operand('n), operand(64)) -> unit
function FCVTD_FROM_INTEGER(size, src, dst) = {
  write_fp(dst, fp_from_integer(64, as_signed(read(src))))
}

val FCVTD_TO_INTEGER : forall 'n, 'n in {8, 16, 32, 64}. (int('n), operand(64), operand('n)) -> unit
function FCVTD_TO_INTEGER(size, src, dst) = {
  write_fp_sign_extended(dst, fp_to_signed(size, read(src)))
}
