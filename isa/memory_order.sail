// Atomic memory operations. The memory order does not change the result for one logical processor; the Memory Model
// chapter gives what it orders.

$[sail_helper "Memory"]
val atomic_compare_swap : forall 'n, 'n in {8, 16, 32, 64}. (address, bits('n), bits('n), MEMORY_ORDER) -> bits('n)
function atomic_compare_swap(location, expected, desired, _) = {
  let bytes = length(expected) / 8;
  assert(8 * bytes == length(expected));
  let translations = translate_access(location, bytes, ACCESS_ATOMIC, user_domain());
  let observed : bits('n) = physical_read(bytes, translations);
  if observed == expected then physical_write(bytes, translations, desired);
  observed
}
