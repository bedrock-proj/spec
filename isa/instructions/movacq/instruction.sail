val MOVACQ : forall 'n, 'n in {8, 16, 32, 64}. (int('n), address, operand('n)) -> unit
function MOVACQ(size, memory, dst) = {
  write(dst, read_acquire(memory))
}
