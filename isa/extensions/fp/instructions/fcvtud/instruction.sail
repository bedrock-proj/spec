val FCVTUD_FROM_INTEGER : forall 'n, 'n in {8, 16, 32, 64}. (int('n), operand('n), operand(64)) -> unit
function FCVTUD_FROM_INTEGER(size, src, dst) = {
  write_fp(dst, fp_from_integer(64, as_unsigned(read(src))))
}

val FCVTUD_TO_INTEGER : forall 'n, 'n in {8, 16, 32, 64}. (int('n), operand(64), operand('n)) -> unit
function FCVTUD_TO_INTEGER(size, src, dst) = {
  write_fp(dst, fp_to_unsigned(size, read(src)))
}
