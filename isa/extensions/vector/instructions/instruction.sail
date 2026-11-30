// The elements of a vector operand in a register or in contiguous memory, and the packed predicate values that the
// vector instructions write, as the Vector Elements and Predicates sections of the Data Formats chapter give.

// The address of element index of an element size of size bits in the vector at location.
val element_location : (address, int, int) -> address
function element_location(location, index, size) =
  struct {segment = location.segment, offset = location.offset + get_slice_int(64, index * (size / 8), 0)}

// The translations of the active elements of an access to the vector at location. Every active element passes its
// checks before the access reads or writes one, as one access of the instruction.
val element_translations : forall 'n 'e, 'n >= 1 & 'e in {8, 16, 32, 64}.
  (int('n), int('e), vector('n, bool), address, access_kind) -> vector('n, list(translation))
function element_translations(count, size, active, location, kind) = {
  var translations : vector('n, list(translation)) = vector_init([||]);
  foreach (index from 0 to count - 1)
    if active[index] then
      translations[index] = translate_access(element_location(location, index, size), size / 8, kind, user_domain());
  translations
}

$[sail_helper "Vector Elements"]
val read_elements : forall 'n 'e, 'n >= 1 & 'e in {8, 16, 32, 64}.
  (int('n), int('e), vector('n, bool), operand(VECTOR_width)) -> vector('n, bits('e))
function read_elements(count, size, active, source) = match source {
  Memory(location) => {
    let translations = element_translations(count, size, active, location, ACCESS_LOAD);
    var elements : vector('n, bits('e)) = vector_init(sail_zeros(size));
    foreach (index from 0 to count - 1)
      if active[index] then elements[index] = physical_read(size / 8, translations[index]);
    elements
  },
  _ => vector_elements(count, size, read(source)),
}

$[sail_helper "Vector Elements"]
val write_elements : forall 'n 'e, 'n >= 1 & 'e in {8, 16, 32, 64}.
  (int('n), int('e), vector('n, bool), operand(VECTOR_width), vector('n, bits('e))) -> unit
function write_elements(count, size, active, destination, elements) = match destination {
  Memory(location) => {
    let translations = element_translations(count, size, active, location, ACCESS_STORE);
    foreach (index from 0 to count - 1)
      if active[index] then physical_write(size / 8, translations[index], elements[index])
  },
  _ => {
    var merged = vector_elements(count, size, read(destination));
    foreach (index from 0 to count - 1) if active[index] then merged[index] = elements[index];
    write(destination, vector_value(merged))
  },
}

$[sail_helper "Vector Elements"]
val vlen_value : bits(VECTOR_width) -> bits(VECTOR_width)
function vlen_value(value) = vector_value(vector_elements(element_count(64), 64, value))

$[sail_helper "Predicates"]
val predicate_value : forall 'n 'e, 'n >= 1 & 'e in {8, 16, 32, 64}. (int('e), vector('n, bool)) -> bits(PREDICATE_width)
function predicate_value(size, active) = {
  var value : bits(PREDICATE_width) = sail_zeros(sizeof(PREDICATE_width));
  foreach (index from 0 to length(active) - 1)
    if active[index] then value = set_slice_bits(length(value), 1, value, index * (size / 8), 0b1);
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
