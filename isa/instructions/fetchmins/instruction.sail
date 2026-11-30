val FETCHMINS : forall 'n, 'n in {8, 16, 32, 64}. (int('n), MEMORY_ORDER, operand('n), address) -> unit
function FETCHMINS(size, order, value, memory) = {
  let old : bits('n) = atomic_read(memory, order);
  atomic_write(memory, if as_signed(old) <= as_signed(read(value)) then old else read(value));
  write(value, old)
}
