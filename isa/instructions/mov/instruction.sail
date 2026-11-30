val MOV : forall 'n, 'n in {8, 16, 32, 64}. (int('n), operand('n), operand('n)) -> unit
function MOV(size, src, dst) = {
  write(dst, read(src))
}
