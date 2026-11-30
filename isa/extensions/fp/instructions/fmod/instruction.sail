val FMOD : forall 'n, 'n in {32, 64}. (int('n), operand('n), operand('n)) -> unit
function FMOD(size, src, dst) = {
  write_fp(dst, fp_truncated_remainder(read(dst), read(src)))
}
