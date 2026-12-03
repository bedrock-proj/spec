val UCMPXCHG : forall 'n, 'n in {8, 16, 32, 64}.
  (int('n), MEMORY_ORDER, operand('n), operand('n), address) -> unit
function UCMPXCHG(size, order, expected, desired, memory) = {
  let observed = user_atomic_compare_swap(memory, read(expected), read(desired), order);
  write_flags_UCMPXCHG(if observed == read(expected) then 0b1 else 0b0);
  write(expected, observed)
}
