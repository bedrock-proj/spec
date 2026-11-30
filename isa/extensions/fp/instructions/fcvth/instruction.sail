val FCVTH_FROM_FLOAT : forall 'n, 'n in {32, 64}. (int('n), operand('n), operand(16)) -> unit
function FCVTH_FROM_FLOAT(size, src, dst) = {
  write_fp(dst, fp_convert(16, read(src)))
}

val FCVTH_TO_FLOAT : forall 'n, 'n in {32, 64}. (int('n), operand(16), operand('n)) -> unit
function FCVTH_TO_FLOAT(size, src, dst) = {
  write_fp(dst, fp_convert(size, read(src)))
}

val FCVTH_FROM_INTEGER : forall 'n, 'n in {8, 16, 32, 64}. (int('n), operand('n), operand(16)) -> unit
function FCVTH_FROM_INTEGER(size, src, dst) = {
  write_fp(dst, fp_from_integer(16, as_signed(read(src))))
}

val FCVTH_TO_INTEGER : forall 'n, 'n in {8, 16, 32, 64}. (int('n), operand(16), operand('n)) -> unit
function FCVTH_TO_INTEGER(size, src, dst) = {
  write_fp_sign_extended(dst, fp_to_signed(size, read(src)))
}
