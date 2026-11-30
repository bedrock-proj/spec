val FREM : forall 'n, 'n in {32, 64}. (int('n), operand('n), operand('n)) -> unit
function FREM(size, src, dst) = {
  write_fp(dst, fp_remainder(read(dst), read(src)))
}
