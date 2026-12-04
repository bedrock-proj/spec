// The VECTOR extension: its registers, VLEN, and the elements of a vector register.

let max_vlen_log2_quadwords : range(0, 5) = config implementation.max_vlen_log2_quadwords

val max_vlen : unit -> int
function max_vlen() = 64 * pow2(max_vlen_log2_quadwords)

register VECTOR : vector(32, vector_bits)
register PREDICATE : vector(16, bits(256))

bitfield VSTATUS_value : bits(16) = {
  VLEN : 2 .. 0,
}

register VSTATUS : VSTATUS_value

register VECTOR_STATE_MODIFIED : bits(1)

val vector_number : vector_index -> range(0, 31)
function vector_number(Vector_index(n)) = unsigned(n)

val predicate_number : predicate_index -> range(0, 15)
function predicate_number(Predicate_index(n)) = unsigned(n)

// VLEN in bits: 64 times 2 to the power of VSTATUS.VLEN, and at most MAX_VLEN.
val vlen : unit -> int
function vlen() = {
  let selected = 64 * pow2(unsigned(VSTATUS[VLEN]));
  if selected > max_vlen() then max_vlen() else selected
}

// The number of elements of a size in VLEN bits.
val element_count : operation_size -> int
function element_count(size) = tdiv_int(vlen(), size_bits(size))

union clause pending_write = Write_VECTOR : (vector_index, vector_bits)

val pending_vector : (list(pending_write), range(0, 31)) -> option(vector_bits)
function pending_vector(writes, n) = match writes {
  [||] => None(),
  Write_VECTOR(i, v) :: rest => if vector_number(i) == n then Some(v) else pending_vector(rest, n),
  _ :: rest => pending_vector(rest, n),
}

// A committed write of a vector register sets VECTOR_STATE_MODIFIED.
function clause apply_write(Write_VECTOR(i, v)) = {
  VECTOR[vector_number(i)] = v;
  VECTOR_STATE_MODIFIED = 0b1
}

val read_vector : vector_index -> vector_bits
function read_vector(i) = match pending_vector(pending_writes, vector_number(i)) {
  Some(v) => v,
  None() => VECTOR[vector_number(i)],
}

val read_predicate : predicate_index -> bits(256)
function read_predicate(i) = PREDICATE[predicate_number(i)]

// Element i of a size, zero-extended to 64 bits.
val element : (vector_bits, operation_size, int) -> bits(64)
function element(v, size, i) = {
  let w = size_bits(size);
  sail_zero_extend(sail_shiftright(v, i * w)[w - 1 .. 0], 64)
}

val set_element : (vector_bits, operation_size, int, bits(64)) -> vector_bits
function set_element(v, size, i, e) = {
  let w = size_bits(size);
  let mask : vector_bits = sail_shiftleft(sail_zero_extend(sail_ones(w), 2048), i * w);
  (v & not_vec(mask)) | sail_shiftleft(sail_zero_extend(e[w - 1 .. 0], 2048), i * w)
}

// The governing bit of element i of a size: bit i * B of the predicate, for an element of B bytes.
val is_active : (bits(256), operation_size, int) -> bool
function is_active(predicate, size, i) = sail_shiftright(predicate, i * size_bytes(size))[0] == bitone

// Writes the active elements of the values to the destination. An inactive element keeps its value, and the bits
// at VLEN and above become 0.
val write_elements : (vector_index, operation_size, bits(256), vector_bits) -> unit
function write_elements(dst, size, govern, values) = {
  var result : vector_bits = read_vector(dst);
  foreach (i from 0 to element_count(size) - 1) {
    if is_active(govern, size, i) then result = set_element(result, size, i, element(values, size, i))
  };
  let below_vlen : vector_bits = not_vec(sail_shiftleft(sail_ones(2048), vlen()));
  stage_write(Write_VECTOR(dst, result & below_vlen))
}
