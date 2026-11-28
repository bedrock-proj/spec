val CMPXCHG : forall 'n, 'n in {8, 16, 32, 64}.
  (int('n), MEMORY_ORDER, operand('n), operand('n), address) -> unit
function CMPXCHG(size, order, expected, desired, memory) = {
  let observed = atomic_compare_swap(memory, read(expected), read(desired), order);
  write_flags_CMPXCHG(if observed == read(expected) then 0b1 else 0b0);
  write(expected, observed)
}
