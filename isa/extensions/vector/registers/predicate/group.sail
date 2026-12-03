// The governing bits of a predicate register value, as the Predicates section of the Data Formats chapter gives: for an
// element size of B bytes, bit iB governs element i.

$[sail_helper "Vector Elements"]
val predicate_elements : forall 'n 'e, 'n >= 1 & 'e in {8, 16, 32, 64}.
  (int('n), int('e), bits(PREDICATE_width)) -> vector('n, bool)
function predicate_elements(count, size, value) = {
  var active : vector('n, bool) = vector_init(false);
  foreach (index from 0 to count - 1) active[index] = slice(value, index * byte_count(size), 1) == 0b1;
  active
}

// A committed write of a Pn register sets VECTOR_STATE_MODIFIED.
val written_PREDICATE : unit -> unit
function written_PREDICATE() = VECTOR_STATE_MODIFIED = 0b1

$[sail_helper "Predicates"]
val read_predicate_memory : address -> bits(PREDICATE_width)
function read_predicate_memory(location) = match vlen() {
  64 => sail_zero_extend(read_memory_without_mmio(8, location), sizeof(PREDICATE_width)),
  128 => sail_zero_extend(read_memory_without_mmio(16, location), sizeof(PREDICATE_width)),
  256 => sail_zero_extend(read_memory_without_mmio(32, location), sizeof(PREDICATE_width)),
  512 => sail_zero_extend(read_memory_without_mmio(64, location), sizeof(PREDICATE_width)),
  1024 => sail_zero_extend(read_memory_without_mmio(128, location), sizeof(PREDICATE_width)),
  2048 => read_memory_without_mmio(256, location),
}

$[sail_helper "Predicates"]
val write_predicate_memory : (address, bits(PREDICATE_width)) -> unit
function write_predicate_memory(location, value) = match vlen() {
  64 => write_memory_without_mmio(location, value[7 .. 0]),
  128 => write_memory_without_mmio(location, value[15 .. 0]),
  256 => write_memory_without_mmio(location, value[31 .. 0]),
  512 => write_memory_without_mmio(location, value[63 .. 0]),
  1024 => write_memory_without_mmio(location, value[127 .. 0]),
  2048 => write_memory_without_mmio(location, value),
}
