// Memory accesses: the checks of an access in the order of the Memory Address Translation chapter, reads, and the
// stores that the commit writes.

enum access_type = {Read_access, Write_access, Update_access, Atomic_access, Execute_access}

struct access_request = {
  ea : bits(64),
  bytes : int,
  segment : segment_register,
  access : access_type,
  operand : bits(8),
  alignment : int,
}

// The bytes of one leaf mapping that an access covers.
struct physical_chunk = {
  address : bits(64),
  bytes : int,
  leaf_address : option(bits(64)),
}

struct memory_location = {
  request : access_request,
  linear : bits(64),
  chunks : list(physical_chunk),
  mmio : bool,
}

// The OPERAND value of an implicit access.
let implicit_operand : bits(8) = 0xFF

val needed_permissions : access_type -> permissions
function needed_permissions(access) = {
  let user = in_user_mode();
  match access {
    Read_access => struct {read = true, write = false, execute = false, user},
    Write_access => struct {read = false, write = true, execute = false, user},
    Update_access => struct {read = true, write = true, execute = false, user},
    Atomic_access => struct {read = true, write = true, execute = false, user},
    Execute_access => struct {read = false, write = false, execute = true, user},
  }
}

val access_fault : forall ('a : Type). (exception_kind, access_request, option(bits(64)), int) -> 'a
function access_fault(kind, request, linear, walk_level) = {
  let access : page_access = match request.access {
    Read_access => Access_read,
    Execute_access => Access_execute,
    _ => Access_write,
  };
  let access_size : bits(3) = match (request.access, request.bytes) {
    (Execute_access, _) => 0b000,
    (_, 1) => 0b001,
    (_, 2) => 0b010,
    (_, 4) => 0b011,
    (_, 8) => 0b100,
    _ => 0b000,
  };
  let error = [Mk_page_error_code(sail_zeros(64)) with
    ACCESS_SIZE = access_size,
    FAULT_LINEAR_VALID = bool_bit(is_some(linear)),
    FAULT_EA_VALID = 0b1,
    OPERAND = request.operand,
    WALK_LEVEL = get_slice_int(3, walk_level, 0),
    ATOMIC = bool_bit(request.access == Atomic_access),
    USER_DOMAIN = bool_bit(in_user_mode()),
    ACCESS = page_access_bits(access),
  ];
  raise_with(kind, struct {error_code = error.bits, fault_ea = Some(request.ea), fault_linear = linear, aux = None()})
}

val in_device_range : (list(device_range), bits(64)) -> bool
function in_device_range(ranges, address) = match ranges {
  [||] => false,
  r :: rest =>
    (unsigned(address) >= unsigned(r.base) & unsigned(address) < unsigned(r.base) + unsigned(r.size))
    | in_device_range(rest, address),
}

val is_device : bits(64) -> bool
function is_device(address) = in_device_range(device_ranges, address)

val set_accessed : list(bits(64)) -> unit
function set_accessed(leaves) = match leaves {
  [||] => (),
  leaf :: rest => {
    set_descriptor_bit(leaf, 7);
    set_accessed(rest)
  },
}

val reverse_chunks : (list(physical_chunk), list(physical_chunk)) -> list(physical_chunk)
function reverse_chunks(chunks, reversed) = match chunks {
  [||] => reversed,
  c :: rest => reverse_chunks(rest, c :: reversed),
}

// Translates every leaf mapping that the access covers, in increasing linear-address order.
val translate_access : (access_request, bits(64)) -> (list(physical_chunk), bool)
function translate_access(request, linear) = {
  var chunks : list(physical_chunk) = [||];
  var mmio : bool = false;
  var leaves : list(bits(64)) = [||];
  if PTCR[PE] == 0b0 then {
    if unsigned(linear) + request.bytes > pow2(pabits) then
      access_fault(PHYSICAL_ADDRESS_FAULT, request, Some(linear), 0);
    chunks = [|struct {address = linear, bytes = request.bytes, leaf_address = None() : option(bits(64))}|];
    mmio = is_device(linear)
  } else {
    var offset : int = 0;
    var device_with_normal_class : bool = false;
    while offset < request.bytes do {
      let address = wrap64(unsigned(linear) + offset);
      match walk(address, needed_permissions(request.access)) {
        Walk_fault(kind, level) => access_fault(kind, request, Some(linear), level),
        Walk_complete(t) => {
          let in_leaf = t.leaf_bytes - fmod_int(unsigned(address), t.leaf_bytes);
          let bytes = if in_leaf < request.bytes - offset then in_leaf else request.bytes - offset;
          chunks = struct {address = t.physical, bytes, leaf_address = Some(t.leaf_address)} :: chunks;
          leaves = t.leaf_address :: leaves;
          if t.mmio_class then mmio = true
          else if is_device(t.physical) then device_with_normal_class = true;
          offset = offset + bytes
        },
      }
    };
    set_accessed(leaves);
    if device_with_normal_class then access_fault(MEMORY_TYPE_FAULT, request, Some(linear), 0)
  };
  (reverse_chunks(chunks, [||]), mmio)
}

// Completes the checks of an access. The order is segment range, canonical address, translation of each covered
// mapping, physical memory class, MMIO access type, MMIO alignment and then the alignment that the access requires.
val locate_memory : access_request -> memory_location
function locate_memory(request) = {
  let linear : bits(64) = match segment_linear(read_segment(request.segment), request.ea, request.bytes) {
    Some(l) => l,
    None() => access_fault(SEGMENT_BOUNDS_VIOLATION, request, None(), 0),
  };
  if PTCR[PE] == 0b1 then {
    let last = wrap64(unsigned(linear) + request.bytes - 1);
    if not_bool(is_canonical(linear) & is_canonical(last)) then
      access_fault(NONCANONICAL_ADDRESS, request, Some(linear), 0)
  };
  let (chunks, mmio) = translate_access(request, linear);
  if mmio then {
    let allowed_type = (request.access == Read_access | request.access == Write_access)
      & (request.bytes == 1 | request.bytes == 2 | request.bytes == 4 | request.bytes == 8);
    if not_bool(allowed_type) then access_fault(UNSUPPORTED_MMIO_OPERATION, request, Some(linear), 0);
    if fmod_int(unsigned(linear), request.bytes) != 0 then access_fault(MMIO_ALIGNMENT_FAULT, request, Some(linear), 0)
  };
  if request.alignment > 1 & fmod_int(unsigned(request.ea), request.alignment) != 0 then
    access_fault(ALIGNMENT_FAULT, request, Some(linear), 0);
  struct {request, linear, chunks, mmio}
}

// Reads the chunks byte by byte into the value, from its byte k.
val read_chunks : forall 'n, 'n > 0. (list(physical_chunk), int('n), int, bits(8 * 'n)) -> bits(8 * 'n)
function read_chunks(chunks, n, k, value) = match chunks {
  [||] => value,
  c :: rest => {
    var v : bits(8 * 'n) = value;
    foreach (i from 0 to c.bytes - 1) {
      let byte = physical_read(wrap64(unsigned(c.address) + i), 1);
      v = v | sail_shiftleft(sail_zero_extend(byte, 8 * n), 8 * (k + i))
    };
    read_chunks(rest, n, k + c.bytes, v)
  },
}

val memory_read : forall 'n, 'n > 0. (memory_location, int('n)) -> bits(8 * 'n)
function memory_read(location, n) = match location.chunks {
  [|c|] => {
    assert(c.bytes == n, "the chunk covers the access");
    physical_read(c.address, n)
  },
  _ => read_chunks(location.chunks, n, 0, sail_zeros(8 * n)),
}

val chunk_byte : (list(physical_chunk), int) -> bits(8)
function chunk_byte(chunks, k) = match chunks {
  [||] => model_error("a byte outside the access"),
  c :: rest => if k < c.bytes then physical_read(wrap64(unsigned(c.address) + k), 1) else chunk_byte(rest, k - c.bytes),
}

// Byte k of the bytes that the location covers.
val memory_read_byte : (memory_location, int) -> bits(8)
function memory_read_byte(location, k) = chunk_byte(location.chunks, k)

// A store that the commit writes, after every check of the instruction has passed.
struct staged_store = {
  location : memory_location,
  value : bits(64),
  bytes : list(bits(8)),
}

register pending_stores : list(staged_store) = [||]

val memory_write : forall 'n, 'n > 0. (memory_location, int('n), bits(8 * 'n)) -> unit
function memory_write(location, n, value) = {
  var bytes : list(bits(8)) = [||];
  foreach (i from n - 1 downto 0) bytes = slice(value, 8 * i, 8) :: bytes;
  let low : bits(64) = if n <= 8 then sail_zero_extend(value, 64) else sail_zeros(64);
  pending_stores = struct {location, value = low, bytes} :: pending_stores
}

val set_dirty : list(physical_chunk) -> unit
function set_dirty(chunks) = match chunks {
  [||] => (),
  c :: rest => {
    match c.leaf_address {
      Some(leaf) => set_descriptor_bit(leaf, 8),
      None() => (),
    };
    set_dirty(rest)
  },
}

// Writes the bytes to the chunks in order and gives the bytes that remain.
val write_chunks : (list(physical_chunk), list(bits(8))) -> unit
function write_chunks(chunks, bytes) = match chunks {
  [||] => (),
  c :: rest => {
    var remaining : list(bits(8)) = bytes;
    foreach (i from 0 to c.bytes - 1) match remaining {
      b :: more => {
        physical_write(wrap64(unsigned(c.address) + i), 1, b);
        remaining = more
      },
      [||] => model_error("a store has fewer bytes than its chunks"),
    };
    write_chunks(rest, remaining)
  },
}

val write_store : staged_store -> unit
function write_store(store) = {
  set_dirty(store.location.chunks);
  match store.location.chunks {
    [|c|] if store.location.mmio => match c.bytes {
      1 => physical_write(c.address, 1, store.value[7 .. 0]),
      2 => physical_write(c.address, 2, store.value[15 .. 0]),
      4 => physical_write(c.address, 4, store.value[31 .. 0]),
      _ => physical_write(c.address, 8, store.value),
    },
    _ => write_chunks(store.location.chunks, store.bytes),
  }
}

// Writes the stores in the order in which the instruction made them.
val write_stores : list(staged_store) -> unit
function write_stores(stores) = match stores {
  [||] => (),
  s :: rest => {
    write_stores(rest);
    write_store(s)
  },
}

// An atomic compare and exchange: it reads the location, and it writes desired when the value equals expected.
// It gives the value that it read. The memory order orders the operation with the other memory operations of the
// logical processor, and a sequential model has no other memory operation to order.
val atomic_compare_swap : forall 'n, 'n > 0.
  (memory_location, int('n), memory_order, bits(8 * 'n), bits(8 * 'n)) -> bits(8 * 'n)
function atomic_compare_swap(location, n, _, expected, desired) = {
  let observed = memory_read(location, n);
  if observed == expected then memory_write(location, n, desired);
  observed
}
