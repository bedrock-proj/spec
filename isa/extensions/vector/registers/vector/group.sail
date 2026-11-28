// The elements of a vector register value, as the Vector Elements section of the Data Formats chapter gives: for an
// element size of B bytes, element i is bytes iB through iB + B - 1, and there are VLEN / 8B elements.

// The MAX_VLEN of the implementation: 64 times 2 to the MAX_VLEN_LOG2_QUADWORDS value that CPUID reports.
register max_vlen_log2_quadwords : range(0, 5)

val max_vlen : unit -> {64, 128, 256, 512, 1024, 2048}
function max_vlen() = match max_vlen_log2_quadwords {
  0 => 64,
  1 => 128,
  2 => 256,
  3 => 512,
  4 => 1024,
  _ => 2048,
}

// VLEN: the length that VSTATUS.VLEN selects, or MAX_VLEN when that is longer.
val vlen : unit -> {64, 128, 256, 512, 1024, 2048}
function vlen() = {
  let selected = 64 * pow2(unsigned(VSTATUS[VLEN]));
  if selected < max_vlen() then {
    assert(selected == 64 | selected == 128 | selected == 256 | selected == 512 | selected == 1024);
    selected
  } else max_vlen()
}

$[sail_helper "Vector Elements"]
val element_count : forall 'e, 'e in {8, 16, 32, 64}. int('e) -> {'n, 'n >= 1. int('n)}
function element_count(size) = {
  let 'n = vlen() / size;
  assert('n >= 1);
  n
}

$[sail_helper "Vector Elements"]
val vector_elements : forall 'n 'e, 'n >= 1 & 'e in {8, 16, 32, 64}.
  (int('n), int('e), bits(VECTOR_width)) -> vector('n, bits('e))
function vector_elements(count, size, value) = {
  var elements : vector('n, bits('e)) = vector_init(sail_zeros(size));
  foreach (index from 0 to count - 1) elements[index] = slice(value, index * size, size);
  elements
}

$[sail_helper "Vector Elements"]
val vector_value : forall 'n 'e, 'n >= 1 & 'e in {8, 16, 32, 64}. vector('n, bits('e)) -> bits(VECTOR_width)
function vector_value(elements) = {
  let size = length(elements[0]);
  var value : bits(VECTOR_width) = sail_zeros(sizeof(VECTOR_width));
  foreach (index from 0 to length(elements) - 1) value = set_slice_bits(length(value), size, value, index * size, elements[index]);
  value
}

// A committed write of a Vn register sets VECTOR_STATE_MODIFIED.
val written_VECTOR : unit -> unit
function written_VECTOR() = VECTOR_STATE_MODIFIED = 0b1
