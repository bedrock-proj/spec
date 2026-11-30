val FETCHMAXU : forall 'n, 'n in {8, 16, 32, 64}. (int('n), MEMORY_ORDER, operand('n), address) -> unit
function FETCHMAXU(size, order, value, memory) = {
  let old : bits('n) = atomic_read(memory, order);
  atomic_write(memory, if as_unsigned(old) >= as_unsigned(read(value)) then old else read(value));
  write(value, old)
}
