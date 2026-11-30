// Atomic memory operations. The memory order does not change the result for one logical processor; the Memory Model
// chapter gives what it orders.

$[sail_helper "Memory"]
val atomic_compare_swap : forall 'n, 'n in {8, 16, 32, 64}. (address, bits('n), bits('n), MEMORY_ORDER) -> bits('n)
function atomic_compare_swap(location, expected, desired, _) = {
  let bytes = length(expected) / 8;
  assert(8 * bytes == length(expected));
  let translations = translate_aligned(location, bytes, bytes, ACCESS_ATOMIC, user_domain());
  let observed : bits('n) = physical_read(bytes, translations);
  if observed == expected then physical_write(bytes, translations, desired);
  observed
}

// The read of an atomic read-modify-write: it makes the checks of the read and of the write and gives the old value.
// The atomic_write that follows it in the same instruction writes the new value; no other access comes between them.
$[sail_helper "Memory"]
val atomic_read : forall 'n, 'n in {8, 16, 32, 64}. (implicit('n), address, MEMORY_ORDER) -> bits('n)
function atomic_read(width, location, _) = {
  let bytes = width / 8;
  physical_read(bytes, translate_aligned(location, bytes, bytes, ACCESS_ATOMIC, user_domain()))
}

$[sail_helper "Memory"]
val atomic_write : forall 'n, 'n in {8, 16, 32, 64}. (address, bits('n)) -> unit
function atomic_write(location, value) = {
  let bytes = length(value) / 8;
  assert(8 * bytes == length(value));
  physical_write(bytes, translate_aligned(location, bytes, bytes, ACCESS_ATOMIC, user_domain()), value)
}
