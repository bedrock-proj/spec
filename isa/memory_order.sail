// Atomic memory operations, the memory accesses with an ordering, an alignment or a domain of their instruction, the
// non-temporal hint, the writes of two destinations that commit together, and the memory-system effects that change no
// register or memory value. The memory order does not change the result for one logical processor; the Memory Model
// chapter gives what it orders.

$[sail_helper "Memory"]
val atomic_compare_swap : forall 'n, 'n in {8, 16, 32, 64, 128}. (address, bits('n), bits('n), MEMORY_ORDER) -> bits('n)
function atomic_compare_swap(location, expected, desired, _) = {
  let bytes = byte_count(length(expected));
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
  let bytes = byte_count(width);
  physical_read(bytes, translate_aligned(location, bytes, bytes, ACCESS_ATOMIC, user_domain()))
}

$[sail_helper "Memory"]
val atomic_write : forall 'n, 'n in {8, 16, 32, 64}. (address, bits('n)) -> unit
function atomic_write(location, value) = {
  let bytes = byte_count(length(value));
  physical_write(bytes, translate_aligned(location, bytes, bytes, ACCESS_ATOMIC, user_domain()), value)
}

$[sail_helper "Memory"]
val read_acquire : forall 'n, operand_width('n). (implicit('n), address) -> bits('n)
function read_acquire(width, location) = read_memory(width, location)

$[sail_helper "Memory"]
val write_release : forall 'n, operand_width('n). (address, bits('n)) -> unit
function write_release(location, value) = write_memory(location, value)

// A write of a memory operand that its instruction requires to be naturally aligned.
$[sail_helper "Memory"]
val write_aligned_memory : forall 'n, operand_width('n). (address, bits('n)) -> unit
function write_aligned_memory(location, value) = {
  let bytes = byte_count(length(value));
  physical_write(bytes, translate_aligned(location, bytes, bytes, ACCESS_STORE, user_domain()), value)
}

// The operand accesses of a supervisor instruction that accesses user memory: a memory location is accessed in the
// user domain, and a register or an immediate is read or written as read and write do.
$[sail_helper "Memory"]
val read_user : forall 'n, operand_width('n). (implicit('n), operand('n)) -> bits('n)
function read_user(width, source) = match source {
  Memory(location) => {
    let bytes = byte_count(width);
    physical_read(bytes, translate_access(location, bytes, ACCESS_LOAD, true))
  },
  _ => read(source),
}

$[sail_helper "Memory"]
val write_user : forall 'n, operand_width('n). (operand('n), bits('n)) -> unit
function write_user(destination, value) = match destination {
  Memory(location) => {
    let bytes = byte_count(length(value));
    physical_write(bytes, translate_access(location, bytes, ACCESS_STORE, true), value)
  },
  _ => write(destination, value),
}

// The atomic operations of a supervisor instruction that accesses user memory: atomic_compare_swap, atomic_read and
// atomic_write with the access in the user domain.
$[sail_helper "Memory"]
val user_atomic_compare_swap : forall 'n, 'n in {8, 16, 32, 64, 128}.
  (address, bits('n), bits('n), MEMORY_ORDER) -> bits('n)
function user_atomic_compare_swap(location, expected, desired, _) = {
  let bytes = byte_count(length(expected));
  let translations = translate_aligned(location, bytes, bytes, ACCESS_ATOMIC, true);
  let observed : bits('n) = physical_read(bytes, translations);
  if observed == expected then physical_write(bytes, translations, desired);
  observed
}

$[sail_helper "Memory"]
val user_atomic_read : forall 'n, 'n in {8, 16, 32, 64}. (implicit('n), address, MEMORY_ORDER) -> bits('n)
function user_atomic_read(width, location, _) = {
  let bytes = byte_count(width);
  physical_read(bytes, translate_aligned(location, bytes, bytes, ACCESS_ATOMIC, true))
}

$[sail_helper "Memory"]
val user_atomic_write : forall 'n, 'n in {8, 16, 32, 64}. (address, bits('n)) -> unit
function user_atomic_write(location, value) = {
  let bytes = byte_count(length(value));
  physical_write(bytes, translate_aligned(location, bytes, bytes, ACCESS_ATOMIC, true), value)
}

// A hint that the program uses the data of the access to an operand once. The implementation can keep that data out
// of its caches or ignore the hint. The hint makes no access: it translates no address, raises no event and changes no
// register or memory value.
$[sail_helper "Memory System"]
val non_temporal : forall 'n, operand_width('n). operand('n) -> unit
function non_temporal(_) = ()

// The writes of two destinations that commit together: the write of a memory operand, which can raise an event, comes
// before the write of the other operand, so an event of it changes neither destination.
$[sail_helper "Operands"]
val write_together : forall 'n, operand_width('n). (operand('n), bits('n), operand('n), bits('n)) -> unit
function write_together(first, first_value, second, second_value) = match first {
  Memory(_) => {
    write(first, first_value);
    write(second, second_value)
  },
  _ => {
    write(second, second_value);
    write(first, first_value)
  },
}

// The fences, as the Memory Model chapter gives what each one orders.
enum fence_kind = {FENCE_READ, FENCE_WRITE, FENCE_ALL, FENCE_SPECULATION}

instantiation sail_barrier with 'barrier = fence_kind

$[sail_helper "Memory System"]
val fence : fence_kind -> unit
function fence(kind) = if not(trigger_trial) then sail_barrier(kind)

// The cache-maintenance operations on one maintenance block: invalidate, write back, write back and invalidate, in the
// data and unified caches of the coherence domain; invalidate, and write back then invalidate the instruction state, of
// the executing logical processor.
enum cache_operation = {
  CACHE_INVALIDATE_DATA,
  CACHE_WRITE_BACK_DATA,
  CACHE_FLUSH_DATA,
  CACHE_INVALIDATE_INSTRUCTION,
  CACHE_SYNCHRONIZE,
}

// One cache-maintenance operation and the physical address of its maintenance block.
struct cache_maintenance = {operation : cache_operation, block : bits(64)}

instantiation sail_cache_op with 'cache_op = cache_maintenance

// The MAINTENANCE_GRANULE_BYTES of the implementation, as the MAINTENANCE index of the CACHE_TOPOLOGY leaf of CPUID
// reports it. Sail needs an initial value of a register of a set type; it is the least value, as a range type reads.
register maintenance_granule_bytes : {1, 2, 4, 8, 16, 32, 64, 128, 256, 512, 1024, 2048, 4096} = 1

// The access whose permission a cache-maintenance operation needs: an invalidation of data, which discards stores,
// needs the permission of a store; the other operations need the permission of a load.
val maintenance_access : cache_operation -> access_kind
function maintenance_access(operation) = match operation {
  CACHE_INVALIDATE_DATA => ACCESS_STORE,
  _ => ACCESS_LOAD,
}

// The maintenance block of the byte at location: its translation with the checks of one byte of the access that the
// operation needs, in the user domain or not, without alignment, then the physical address rounded down to the
// maintenance granule.
val cache_block : (cache_operation, address, bool) -> cache_maintenance
function cache_block(operation, location, user) =
  match translate_without_access(location, 1, maintenance_access(operation), user) {
    translated :: _ => {
      let granule = maintenance_granule_bytes;
      struct {
        operation = operation,
        block = get_slice_int(64, (unsigned(translated.physical) / granule) * granule, 0),
      }
    },
    [||] => {
      assert(false, "the translation of one byte gives one translation");
      struct {operation = operation, block = sail_zeros(64)}
    },
  }

$[sail_helper "Memory System"]
val maintain_cache : (cache_operation, address) -> unit
function maintain_cache(operation, location) = {
  let maintenance = cache_block(operation, location, user_domain());
  if not(trigger_trial) then sail_cache_op(maintenance)
}

// The cache maintenance of a supervisor instruction that maintains user memory: its check is in the user domain.
$[sail_helper "Memory System"]
val user_maintain_cache : (cache_operation, address) -> unit
function user_maintain_cache(operation, location) = {
  let maintenance = cache_block(operation, location, true);
  if not(trigger_trial) then sail_cache_op(maintenance)
}

// The linear address of the source operand of a TLB invalidation: the segment pre-translation of the byte at a memory
// location, whose event reports no access, or the value of a register.
$[sail_helper "Memory System"]
val linear_address : operand(64) -> bits(64)
function linear_address(source) = match source {
  Memory(location) => try segment_linear_address(location, 1) catch {
    Event(raised, payload) => {
      let context = access_context_of(location, 1, ACCESS_LOAD, user_domain());
      raise_access_event(raised, payload, {context with access = PAGE_ERROR_CODE_ACCESS_NONE}, None())
    },
  },
  _ => read(source),
}
