// Stack memory: the memory at SP in the segment that SS selects, as the Stack Memory section of the Instruction
// Execution chapter gives. A record of N bytes that an instruction writes occupies SP - N through SP - 1, its first
// slot at the lowest address, and SP then holds its value before the instruction minus N. The record is one store, so
// every byte passes its checks before the first byte is written.
//
// The written slots are [first, ..., last]; in the decreasing order of the model, the first slot has the highest
// index.

val write_stack : forall 'k, 'k >= 1. vector('k, bits(64)) -> unit
function write_stack(slots) = {
  let top = SP;
  let count = length(slots);
  var value : bits(64 * 'k) = sail_zeros(64 * count);
  foreach (slot from 0 to count - 1) value = set_slice_bits(64 * count, 64, value, 64 * slot, slots[count - 1 - slot]);
  let location : address = struct {segment = ref SS, offset = top - get_slice_int(64, 8 * count, 0)};
  physical_write(8 * count, translate_access(location, 8 * count, ACCESS_STORE, user_domain()), value);
  SP = top - get_slice_int(64, 8 * count, 0)
}

// A record of N bytes that an instruction reads occupies SP through SP + N - 1, its first slot at the lowest address.
// The read checks every byte before it gives the slots, and it does not change SP; the release of the record then
// adds N to SP, after the instruction has checked each destination. The slots are [first, ..., last], as a write
// takes them.
val read_stack : forall 'k, 'k >= 1. int('k) -> vector('k, bits(64))
function read_stack(count) = {
  let location : address = struct {segment = ref SS, offset = SP};
  let value : bits(64 * 'k) = physical_read(8 * count, translate_access(location, 8 * count, ACCESS_LOAD, user_domain()));
  var slots : vector('k, bits(64)) = vector_init(sail_zeros(64));
  foreach (slot from 0 to count - 1) slots[count - 1 - slot] = slice(value, 64 * slot, 64);
  slots
}

val release_stack : int -> unit
function release_stack(bytes) = SP = SP + get_slice_int(64, bytes, 0)
