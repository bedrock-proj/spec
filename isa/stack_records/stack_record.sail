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
