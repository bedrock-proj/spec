val MOVREL : forall 'n, 'n in {8, 16, 32, 64}. (int('n), operand('n), address) -> unit
function MOVREL(size, src, memory) = {
  write_release(memory, read(src))
}
