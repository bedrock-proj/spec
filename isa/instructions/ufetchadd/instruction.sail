val UFETCHADD : forall 'n, 'n in {8, 16, 32, 64}. (int('n), MEMORY_ORDER, operand('n), address) -> unit
function UFETCHADD(size, order, value, memory) = {
  let old : bits('n) = user_atomic_read(memory, order);
  user_atomic_write(memory, old + read(value));
  write(value, old)
}
