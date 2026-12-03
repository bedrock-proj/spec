// The elements of a vector operand in a register or in contiguous memory, and the packed predicate values that the
// vector instructions write, as the Vector Elements and Predicates sections of the Data Formats chapter give.

// The address of element index of an element size of size bits in the vector at location.
val element_location : forall 'e, 'e in {8, 16, 32, 64}. (address, int, int('e)) -> address
function element_location(location, index, size) =
  {location with offset = location.offset + get_slice_int(64, index * byte_count(size), 0)}

// The translations of the active elements of an access to the vector at location, as one memory operand: the range
// and canonical checks of every active element, then the translation of every active element, then the physical
// memory class check of every active element. An active element in MMIO then raises UNSUPPORTED_MMIO_OPERATION. The
// trigger evaluation of each active element follows.
val element_translations : forall 'n 'e, 'n >= 1 & 'e in {8, 16, 32, 64}.
  (int('n), int('e), vector('n, bool), address, access_kind) -> vector('n, list(translation))
function element_translations(count, size, active, location, kind) = {
  let bytes = byte_count(size);
  var contexts : vector('n, access_context) =
    vector_init(access_context_of(location, bytes, kind, user_domain()));
  foreach (index from 0 to count - 1)
    contexts[index] = access_context_of(element_location(location, index, size), bytes, kind, user_domain());
  var linears : vector('n, bits(64)) = vector_init(sail_zeros(64));
  foreach (index from 0 to count - 1)
    if active[index] then linears[index] = checked_linear(contexts[index], bytes);
  var translations : vector('n, list(translation)) = vector_init([||]);
  foreach (index from 0 to count - 1)
    if active[index] then translations[index] = checked_translations(contexts[index], linears[index], bytes, kind);
  var mmio : vector('n, bool) = vector_init(false);
  foreach (index from 0 to count - 1)
    if active[index] then mmio[index] = checked_class(contexts[index], linears[index], translations[index]);
  foreach (index from 0 to count - 1)
    if active[index] & mmio[index] then
      raise_event_payload(UNSUPPORTED_MMIO_OPERATION, page_payload(contexts[index], Some(linears[index]), 0b000));
  foreach (index from 0 to count - 1)
    if active[index] then
      watch_access(element_location(location, index, size), linears[index], bytes, kind, user_domain(), false);
  translations
}

$[sail_helper "Vector Elements"]
val read_elements : forall 'n 'e, 'n >= 1 & 'e in {8, 16, 32, 64}.
  (int('n), int('e), vector('n, bool), operand(VECTOR_width)) -> vector('n, bits('e))
function read_elements(count, size, active, source) = match source {
  Memory(location) => {
    let bytes = byte_count(size);
    let translations = element_translations(count, size, active, location, ACCESS_LOAD);
    var elements : vector('n, bits('e)) = vector_init(sail_zeros(size));
    foreach (index from 0 to count - 1)
      if active[index] then elements[index] = physical_read(bytes, translations[index]);
    elements
  },
  _ => vector_elements(count, size, read(source)),
}

$[sail_helper "Vector Elements"]
val write_elements : forall 'n 'e, 'n >= 1 & 'e in {8, 16, 32, 64}.
  (int('n), int('e), vector('n, bool), operand(VECTOR_width), vector('n, bits('e))) -> unit
function write_elements(count, size, active, destination, elements) = match destination {
  Memory(location) => {
    let bytes = byte_count(size);
    let translations = element_translations(count, size, active, location, ACCESS_STORE);
    foreach (index from 0 to count - 1)
      if active[index] then physical_write(bytes, translations[index], elements[index])
  },
  _ => {
    var merged = vector_elements(count, size, read(destination));
    foreach (index from 0 to count - 1) if active[index] then merged[index] = elements[index];
    write(destination, vector_value(merged))
  },
}

$[sail_helper "Vector Elements"]
val read_counts : forall 'n 'e, 'n >= 1 & 'e in {8, 16, 32, 64}.
  (int('n), int('e), vector('n, bool), operand(VECTOR_width)) -> vector('n, bits('e))
function read_counts(count, size, active, source) = match source {
  Immediate(value) => vector_init(sail_mask(size, value)),
  _ => read_elements(count, size, active, source),
}

$[sail_helper "Vector Elements"]
val container_value : forall 'c 'e, 'c in {8, 16, 32, 64} & 'e in {8, 16, 32, 64}. (int('e), bits('c)) -> bits('e)
function container_value(size, container) = sail_mask(size, container)

$[sail_helper "Vector Elements"]
val vlen_value : bits(VECTOR_width) -> bits(VECTOR_width)
function vlen_value(value) = vector_value(vector_elements(element_count(64), 64, value))

$[sail_helper "Predicates"]
val predicate_value : forall 'n 'e, 'n >= 1 & 'e in {8, 16, 32, 64}. (int('e), vector('n, bool)) -> bits(PREDICATE_width)
function predicate_value(size, active) = {
  var value : bits(PREDICATE_width) = sail_zeros(sizeof(PREDICATE_width));
  foreach (index from 0 to length(active) - 1)
    if active[index] then value = set_slice_bits(length(value), 1, value, index * byte_count(size), 0b1);
  value
}

$[sail_helper "Predicates"]
val packed_predicate : bits(PREDICATE_width) -> bits(PREDICATE_width)
function packed_predicate(value) = predicate_value(8, predicate_elements(element_count(8), 8, value))

$[sail_helper "Predicates"]
val elements_between : forall 'n, 'n >= 1. (int('n), int, int) -> vector('n, bool)
function elements_between(count, first, last) = {
  var active : vector('n, bool) = vector_init(false);
  foreach (index from 0 to count - 1) active[index] = first <= index & index < last;
  active
}

// The per-element address operand of a gather or scatter: a base register, then a stride register or an index vector
// whose element the address scales by the element size or not, and a displacement, as the Gather and Scatter
// Addresses section of the Effective Addresses chapter gives.
struct element_address = {
  base : option(operand(64)),
  stride : option(operand(64)),
  index : option(operand(VECTOR_width)),
  scaled : bool,
  displacement : bits(64),
  explicit : explicit_operand,
}

// The address of element index of the address operand for an element size of size bits.
val element_address_of : forall 'e, 'e in {8, 16, 32, 64}. (element_address, int('e), int) -> address
function element_address_of(address, size, index) = {
  let base : int = match address.base {
    Some(general) => as_unsigned(read(general) : bits(64)),
    None() => 0,
  };
  let offset : int = match (address.stride, address.index) {
    (Some(stride), _) => base + index * as_signed(read(stride) : bits(64)),
    (None(), Some(vector)) => {
      let element : bits('e) = slice(read(vector) : bits(VECTOR_width), index * size, size);
      match address.base {
        None() => as_unsigned(element),
        Some(_) => if address.scaled then base + as_unsigned(element) * byte_count(size) else base + as_signed(element),
      }
    },
    (None(), None()) => base,
  };
  struct {
    segment = ref DS,
    offset = integer_bits(offset + as_unsigned(address.displacement)),
    explicit = Some(address.explicit),
  }
}

$[sail_helper "Gather and Scatter"]
val read_element_at : forall 'e, 'e in {8, 16, 32, 64}. (element_address, int('e), int) -> bits('e)
function read_element_at(address, size, index) = read_memory_without_mmio(element_address_of(address, size, index))

$[sail_helper "Gather and Scatter"]
val write_element_at : forall 'e, 'e in {8, 16, 32, 64}. (element_address, int('e), int, bits('e)) -> unit
function write_element_at(address, size, index, value) =
  write_memory_without_mmio(element_address_of(address, size, index), value)

$[sail_helper "Gather and Scatter"]
val any_element : forall 'n, 'n >= 1. vector('n, bool) -> bool
function any_element(elements) = {
  var found : bool = false;
  foreach (index from 0 to length(elements) - 1) if elements[index] then found = true;
  found
}

$[sail_helper "Gather and Scatter"]
val select_pending_element : forall 'n, 'n >= 1. vector('n, bool) -> {'i, 0 <= 'i & 'i < 'n. int('i)}
function select_pending_element(pending) = {
  var selected : range(0, 'n - 1) = 0;
  var found : bool = false;
  foreach (index from 0 to length(pending) - 1)
    if pending[index] & not(found) then {
      selected = index;
      found = true
    };
  assert(found, "a gather or scatter selects an element only while one is pending");
  selected
}
