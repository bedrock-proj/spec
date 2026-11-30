val FETCHXCHG : forall 'n, 'n in {8, 16, 32, 64}. (int('n), MEMORY_ORDER, operand('n), address) -> unit
function FETCHXCHG(size, order, value, memory) = {
  let old : bits('n) = atomic_read(memory, order);
  atomic_write(memory, read(value));
  write(value, old)
}
