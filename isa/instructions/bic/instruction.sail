val BIC : forall 'n, 'n in {8, 16, 32, 64}. (int('n), operand('n), operand('n)) -> unit
function BIC(size, src, dst) = {
  write(dst, read(dst) & not(read(src)))
}
