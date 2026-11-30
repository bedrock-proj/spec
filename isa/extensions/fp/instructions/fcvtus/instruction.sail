val FCVTUS_FROM_INTEGER : forall 'n, 'n in {8, 16, 32, 64}. (int('n), operand('n), operand(32)) -> unit
function FCVTUS_FROM_INTEGER(size, src, dst) = {
  write_fp(dst, fp_from_integer(32, as_unsigned(read(src))))
}

val FCVTUS_TO_INTEGER : forall 'n, 'n in {8, 16, 32, 64}. (int('n), operand(32), operand('n)) -> unit
function FCVTUS_TO_INTEGER(size, src, dst) = {
  write_fp(dst, fp_to_unsigned(size, read(src)))
}
