val FCVTUH_FROM_INTEGER : forall 'n, 'n in {8, 16, 32, 64}. (int('n), operand('n), operand(16)) -> unit
function FCVTUH_FROM_INTEGER(size, src, dst) = {
  write_fp(dst, fp_from_integer(16, as_unsigned(read(src))))
}

val FCVTUH_TO_INTEGER : forall 'n, 'n in {8, 16, 32, 64}. (int('n), operand(16), operand('n)) -> unit
function FCVTUH_TO_INTEGER(size, src, dst) = {
  write_fp(dst, fp_to_unsigned(size, read(src)))
}
