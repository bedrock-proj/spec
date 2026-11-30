val CMPXCHGP : (MEMORY_ORDER, operand(128), operand(128), address) -> unit
function CMPXCHGP(order, expected, desired, memory) = {
  let observed = atomic_compare_swap(memory, read(expected), read(desired), order);
  write_flags_CMPXCHGP(if observed == read(expected) then 0b1 else 0b0);
  write(expected, observed)
}
