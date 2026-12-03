// Memory accesses through a segment and address translation, as the Memory Address Translation chapter gives. An
// access checks its bytes in the order of the Access Ranges and the Physical Memory Classes and MMIO sections: segment
// range, canonical linear address, the translation of each byte in increasing linear-address order, physical class,
// MMIO access type, then alignment. It reads or writes memory only after every check.

// The place of the explicit operand that a location comes from, each number from 0 in the syntax order of its form:
// among the explicit operands (the operand number of the page error code), and among the explicit operands that can
// address memory (the operand number of the memory watchpoint error code).
struct explicit_operand = {
  operand : int,
  memory_operand : int,
}

// A memory location: a segment and an offset in it, and its explicit operand, or None for an implicit access.
struct address = {
  segment : register(SEGMENT_value),
  offset : bits(64),
  explicit : option(explicit_operand),
}

// The location of an access that no explicit memory operand gives: an implicit access, or an address that an
// instruction computes.
$[sail_helper "Address Translation"]
val implicit_location : (register(SEGMENT_value), bits(64)) -> address
function implicit_location(segment, offset) = struct {segment = segment, offset = offset, explicit = None()}

enum access_kind = {ACCESS_LOAD, ACCESS_STORE, ACCESS_ATOMIC, ACCESS_FETCH}

// The PABITS of the implementation, as the PARAMETERS index of the ADDRESS_WIDTHS leaf of CPUID reports it.
register pabits : range(32, 56)

// The device addresses of the platform: the physical addresses from platform_device_base up to platform_device_limit
// are of the device class, and every other physical address is of the normal class.
register platform_device_base : bits(64)
register platform_device_limit : bits(64)

// Physical memory: the memory of the Sail emulator, one byte at an address.
val emulator_read = impure "emulator_read_mem" : forall 'n, 'n > 0. (int(64), bits(64), int('n)) -> bits(8 * 'n)
val emulator_write = impure "emulator_write_mem" : forall 'n, 'n > 0. (int(64), bits(64), int('n), bits(8 * 'n)) -> bool

val physical_read_byte : bits(64) -> bits(8)
function physical_read_byte(physical) = emulator_read(64, physical, 1)

val physical_write_byte : (bits(64), bits(8)) -> unit
function physical_write_byte(physical, value) = {
  let _ = emulator_write(64, physical, 1, value);
  ()
}

val descriptor_read : int -> bits(64)
function descriptor_read(physical) = {
  var value : bits(64) = sail_zeros(64);
  foreach (byte from 0 to 7)
    value[8 * byte + 7 .. 8 * byte] = physical_read_byte(get_slice_int(64, physical + byte, 0));
  value
}

val descriptor_write : (int, bits(64)) -> unit
function descriptor_write(physical, value) =
  foreach (byte from 0 to 7)
    physical_write_byte(get_slice_int(64, physical + byte, 0), value[8 * byte + 7 .. 8 * byte])

// The modes of a segment value, as its format gives. The downward bounds-only modes share one mode: they differ only
// in span.
enum segment_mode = {SEGMENT_DISABLED, SEGMENT_DOWNWARD, SEGMENT_WINDOW, SEGMENT_UPWARD, SEGMENT_RESERVED}

val segment_mode_of : SEGMENT_value -> segment_mode
function segment_mode_of(segment) = {
  let e = unsigned(segment[E]);
  let m = unsigned(segment[M]);
  if e >= 6 then (if segment[B] == 0b0 then SEGMENT_WINDOW else SEGMENT_UPWARD)
  else if e == 0 & m == 0 then SEGMENT_DISABLED
  else if segment[B] == 0b1 & (m != 0 | e == 5) then SEGMENT_DOWNWARD
  else SEGMENT_RESERVED
}

val segment_base : SEGMENT_value -> int
function segment_base(segment) = unsigned(segment[BASE_PAGE]) * 16384

// The span of a downward bounds-only, translated-window or upward bounds-only segment value.
val segment_span : SEGMENT_value -> int
function segment_span(segment) = {
  let e = unsigned(segment[E]);
  let m = unsigned(segment[M]);
  if e >= 6 then (m + 1) * pow2(e - 6)
  else if m == 0 then segment_base(segment)
  else m * pow2(e) * 16384
}

// A segment value is valid when it is not reserved.
$[sail_helper "Address Translation"]
val valid_segment : SEGMENT_value -> bool
function valid_segment(segment) = segment_mode_of(segment) != SEGMENT_RESERVED

// Whether a segment covers the offset o of a byte, from 0 through 2^64 - 1. The distances are modulo 2^64.
val segment_covers : (SEGMENT_value, int) -> bool
function segment_covers(segment, o) = {
  let base = segment_base(segment);
  let span = segment_span(segment);
  match segment_mode_of(segment) {
    SEGMENT_DISABLED => false,
    SEGMENT_DOWNWARD => emod_int(base - 1 - o, pow2(64)) < span,
    SEGMENT_WINDOW => o < span,
    SEGMENT_UPWARD => emod_int(o - base, pow2(64)) < span,
    SEGMENT_RESERVED => false,
  }
}

// Segment pre-translation of the bytes of an access at offset: each byte k from 0 through bytes - 1 has the offset
// (offset + k) mod 2^64, and the segment must cover it. The result is the linear address of the first byte.
val segment_linear_address : forall 'k, 'k > 0. (address, int('k)) -> bits(64)
function segment_linear_address(location, bytes) = {
  let segment = *(location.segment);
  let a = unsigned(location.offset);
  foreach (k from 0 to (bytes - 1))
    if not(segment_covers(segment, emod_int(a + k, pow2(64)))) then raise_event(SEGMENT_BOUNDS_VIOLATION);
  match segment_mode_of(segment) {
    SEGMENT_WINDOW => get_slice_int(64, segment_base(segment) + a, 0),
    _ => location.offset,
  }
}

// The segment pre-translation of the byte at a location, or None when the segment does not cover the byte.
$[sail_helper "Address Translation"]
val segment_pre_translation : address -> option(bits(64))
function segment_pre_translation(location) =
  try Some(segment_linear_address(location, 1)) catch {
    Event(_, _) => None(),
  }

val is_empty : forall ('a : Type). list('a) -> bool
function is_empty(items) = match items {
  [||] => true,
  _ => false,
}

val linear_byte : (bits(64), int) -> bits(64)
function linear_byte(linear, byte) = get_slice_int(64, unsigned(linear) + byte, 0)

val paging_format : unit -> PTCR_TT
function paging_format() = {
  let selector = PTCR[TT];
  let format = PTCR_TT_bits_backwards(truncate(selector, 2));
  assert(sail_zero_extend(PTCR_TT_bits(format), length(selector)) == selector);
  format
}

// Whether CPUID TRANSLATION_FORMATS reports the paging format that a PTCR.TT value selects. A value that selects no
// format is not reported.
val translation_format_reported : bits(3) -> bool
function translation_format_reported(selector) =
  if selector[2] == bitone | not(PTCR_TT_bits_backwards_matches(selector[1 .. 0])) then false
  else match PTCR_TT_bits_backwards(selector[1 .. 0]) {
    PTCR_TT_LA45 => CPUID_ADDRESS_WIDTHS_TRANSLATION_FORMATS[LA45] == 0b1,
    PTCR_TT_LA56 => CPUID_ADDRESS_WIDTHS_TRANSLATION_FORMATS[LA56] == 0b1,
  }

val canonical : bits(64) -> bool
function canonical(linear) = {
  let sign = PAGE_TABLE_sign_bit(paging_format());
  let above = unsigned(linear) / pow2(sign);
  above == 0 | above == pow2(64 - sign) - 1
}

struct permissions = {
  read : bool,
  write : bool,
  execute : bool,
  user : bool,
}

// An access in the user domain needs the user-domain permission. An access of an instruction in user mode is in the
// user domain.
val user_domain : unit -> bool
function user_domain() = STATUS[PM] == 0b0

val permits : (permissions, access_kind, bool) -> bool
function permits(granted, kind, user) = {
  let needed : bool = match kind {
    ACCESS_LOAD => granted.read,
    ACCESS_STORE => granted.write,
    ACCESS_ATOMIC => granted.read & granted.write,
    ACCESS_FETCH => granted.execute,
  };
  needed & (not(user) | granted.user)
}

// The effective permissions also decide the domain: an access in the supervisor domain needs effective permissions
// without the user-domain permission. A table pointer cannot decide it, because a level below can still remove that
// permission.
val effective_permits : (permissions, access_kind, bool) -> bool
function effective_permits(granted, kind, user) = permits(granted, kind, user) & granted.user == user

struct translation = {
  physical : bits(64),
  paged : bool,
  mmio_class : bool,
  leaf : int,
}

val leaf_permissions : PAGE_TABLE_LEAF -> permissions
function leaf_permissions(leaf) = {
  let (read, write, execute) : (bool, bool, bool) = match PAGE_TABLE_AM_bits_backwards(leaf[AM]) {
    PAGE_TABLE_AM_R => (true, false, false),
    PAGE_TABLE_AM_W => (false, true, false),
    PAGE_TABLE_AM_X => (false, false, true),
    PAGE_TABLE_AM_RW => (true, true, false),
    PAGE_TABLE_AM_RX => (true, false, true),
    PAGE_TABLE_AM_MMIO_R => (true, false, false),
    PAGE_TABLE_AM_MMIO_W => (false, true, false),
    PAGE_TABLE_AM_MMIO_RW => (true, true, false),
  };
  struct {read = read, write = write, execute = execute, user = leaf[U] == 0b1}
}

val mmio_class : PAGE_TABLE_LEAF -> bool
function mmio_class(leaf) = match PAGE_TABLE_AM_bits_backwards(leaf[AM]) {
  PAGE_TABLE_AM_MMIO_R => true,
  PAGE_TABLE_AM_MMIO_W => true,
  PAGE_TABLE_AM_MMIO_RW => true,
  _ => false,
}

val representable : int -> bool
function representable(physical) = physical < pow2(pabits)

val table_bytes : PAGE_TABLE_LEVEL -> int
function table_bytes(level) = 8 * pow2(PAGE_TABLE_index_bits(level))

// A table-pointer descriptor of a level is structurally valid when it sets no reserved bit, its next table is
// representable and aligned to the size of the table of the level below, and it grants at least one of R, W and X.
val valid_table_pointer : (bits(64), PAGE_TABLE_LEVEL) -> bool
function valid_table_pointer(value, level) = {
  let pointer = Mk_PAGE_TABLE_TABLE(value);
  let next = unsigned(pointer[NEXT_TABLE]) * pow2(12);
  let aligned : bool = match PAGE_TABLE_level_below(level) {
    Some(lower) => next % table_bytes(lower) == 0,
    None() => false,
  };
  (value & PAGE_TABLE_TABLE_reserved) == sail_zeros(64) & representable(next) & aligned
  & not(pointer[R] == 0b0 & pointer[W] == 0b0 & pointer[X] == 0b0)
}

// A leaf descriptor of a level is structurally valid when it sets no reserved bit and its frame is representable and
// aligned to the range that the level maps.
val valid_leaf : (bits(64), PAGE_TABLE_LEVEL) -> bool
function valid_leaf(value, level) = {
  let leaf = Mk_PAGE_TABLE_LEAF(value);
  let frame = unsigned(leaf[PFN]) * pow2(14);
  (value & PAGE_TABLE_LEAF_reserved) == sail_zeros(64) & representable(frame)
  & frame % pow2(PAGE_TABLE_index_lsb(level)) == 0
}

// The number of a page-table level, from 1 (L1) through 4 (L4).
val walk_level : PAGE_TABLE_LEVEL -> bits(3)
function walk_level(level) = match level {
  PAGE_TABLE_LEVEL_L1 => 0b001,
  PAGE_TABLE_LEVEL_L2 => 0b010,
  PAGE_TABLE_LEVEL_L3 => 0b011,
  PAGE_TABLE_LEVEL_L4 => 0b100,
}

// An event that the walk finds at a level, with the level as the WALK_LEVEL of its page error code. The access that
// made the walk completes the payload (raise_access_event).
val raise_walk_event : forall ('a : Type). (event, PAGE_TABLE_LEVEL) -> 'a
function raise_walk_event(raised, level) = {
  let error_code = [Mk_PAGE_ERROR_CODE(sail_zeros(64)) with WALK_LEVEL = walk_level(level)];
  raise_event_payload(raised, {no_payload with ERROR_CODE = error_code.bits})
}

// The walk of one linear address, from the root level of the paging format that PTCR.TT selects. At each level it
// checks the descriptor for presence and structure. For an access of a kind, in the user domain or not, it then checks
// the accumulated permissions, at the leaf the effective permissions, and sets A. A query (None) checks no permission
// and writes no descriptor.
val walk : (bits(64), option((access_kind, bool))) -> translation
function walk(linear, access) = {
  if is_some(access) & PMC[EN] == 0b1 then PTWALK = PTWALK + 0x0000000000000001;
  var level = PAGE_TABLE_root(paging_format());
  var table = unsigned(PTCR[ROOT_PAGE]) * pow2(14);
  var granted : permissions = struct {read = true, write = true, execute = true, user = true};
  var result : option(translation) = None();
  while is_none(result) do {
    let lsb = PAGE_TABLE_index_lsb(level);
    let index = (unsigned(linear) / pow2(lsb)) % pow2(PAGE_TABLE_index_bits(level));
    let entry = table + 8 * index;
    let value = descriptor_read(entry);
    if value[0] == bitzero then raise_walk_event(PAGE_NOT_PRESENT, level);
    if value[1] == bitone then {
      if not(valid_table_pointer(value, level)) then raise_walk_event(MALFORMED_PAGE_TABLE_ENTRY, level);
      let pointer = Mk_PAGE_TABLE_TABLE(value);
      let next = unsigned(pointer[NEXT_TABLE]) * pow2(12);
      let below = PAGE_TABLE_level_below(level);
      granted = struct {
        read = granted.read & pointer[R] == 0b1,
        write = granted.write & pointer[W] == 0b1,
        execute = granted.execute & pointer[X] == 0b1,
        user = granted.user & pointer[U] == 0b1,
      };
      match access {
        Some((kind, user)) => {
          if not(permits(granted, kind, user)) then raise_walk_event(PAGE_PERMISSION_VIOLATION, level);
          descriptor_write(entry, [pointer with A = 0b1].bits)
        },
        None() => (),
      };
      table = next;
      match below {
        Some(lower) => level = lower,
        None() => (),
      }
    } else {
      if not(valid_leaf(value, level)) then raise_walk_event(MALFORMED_PAGE_TABLE_ENTRY, level);
      let leaf = Mk_PAGE_TABLE_LEAF(value);
      let frame = unsigned(leaf[PFN]) * pow2(14);
      let own = leaf_permissions(leaf);
      granted = struct {
        read = granted.read & own.read,
        write = granted.write & own.write,
        execute = granted.execute & own.execute,
        user = granted.user & own.user,
      };
      match access {
        Some((kind, user)) => {
          if not(effective_permits(granted, kind, user)) then raise_walk_event(PAGE_PERMISSION_VIOLATION, level);
          descriptor_write(entry, [leaf with A = 0b1].bits)
        },
        None() => (),
      };
      result = Some(struct {
        physical = get_slice_int(64, frame + unsigned(linear) % pow2(lsb), 0),
        paged = true,
        mmio_class = mmio_class(leaf),
        leaf = entry,
      })
    }
  };
  match result {
    Some(found) => found,
    None() => raise_event(PAGE_NOT_PRESENT),
  }
}

val translate_byte : (bits(64), access_kind, bool) -> translation
function translate_byte(linear, kind, user) = {
  if PTCR[PE] == 0b1 then walk(linear, Some((kind, user)))
  else {
    if not(representable(unsigned(linear))) then raise_event(PHYSICAL_ADDRESS_FAULT);
    struct {physical = linear, paged = false, mmio_class = false, leaf = 0}
  }
}

val device : bits(64) -> bool
function device(physical) =
  unsigned(platform_device_base) <= unsigned(physical) & unsigned(physical) < unsigned(platform_device_limit)

// What the page error code of an event of an access reports, as the description of the page error code gives: the
// location and bytes of the access, its kind (NONE for a translation without an access, WRITE for an atomic
// read-modify-write), whether it is atomic, and whether it uses the user-domain permission path.
struct access_context = {
  location : address,
  bytes : int,
  access : PAGE_ERROR_CODE_ACCESS,
  atomic : bool,
  user : bool,
}

val access_context_of : (address, int, access_kind, bool) -> access_context
function access_context_of(location, bytes, kind, user) = struct {
  location = location,
  bytes = bytes,
  access = match kind {
    ACCESS_LOAD => PAGE_ERROR_CODE_ACCESS_READ,
    ACCESS_STORE => PAGE_ERROR_CODE_ACCESS_WRITE,
    ACCESS_ATOMIC => PAGE_ERROR_CODE_ACCESS_WRITE,
    ACCESS_FETCH => PAGE_ERROR_CODE_ACCESS_EXECUTE,
  },
  atomic = kind == ACCESS_ATOMIC,
  user = user,
}

// The transfer width of an access: B, W, L or Q for a data access of 1, 2, 4 or 8 bytes, else unavailable. An
// instruction fetch and a translation without an access have no transfer width.
val access_size : access_context -> PAGE_ERROR_CODE_ACCESS_SIZE
function access_size(context) =
  if context.access == PAGE_ERROR_CODE_ACCESS_EXECUTE | context.access == PAGE_ERROR_CODE_ACCESS_NONE then
    PAGE_ERROR_CODE_ACCESS_SIZE_UNAVAILABLE
  else match context.bytes {
    1 => PAGE_ERROR_CODE_ACCESS_SIZE_B,
    2 => PAGE_ERROR_CODE_ACCESS_SIZE_W,
    4 => PAGE_ERROR_CODE_ACCESS_SIZE_L,
    8 => PAGE_ERROR_CODE_ACCESS_SIZE_Q,
    _ => PAGE_ERROR_CODE_ACCESS_SIZE_UNAVAILABLE,
  }

// The payload of an event of an access: the page error code, FAULT_EA, the effective address of the access before
// segment pre-translation, and FAULT_LINEAR, its linear address after segment pre-translation, or 0 when the segment
// range check failed. OPERAND is the operand number of the explicit operand, or 0xFF for an implicit access.
val page_payload : (access_context, option(bits(64)), bits(3)) -> FRAME_payload
function page_payload(context, linear, level) = struct {
  ERROR_CODE = [Mk_PAGE_ERROR_CODE(sail_zeros(64)) with
    ACCESS = PAGE_ERROR_CODE_ACCESS_bits(context.access),
    USER_DOMAIN = if context.user then 0b1 else 0b0,
    ATOMIC = if context.atomic then 0b1 else 0b0,
    WALK_LEVEL = level,
    OPERAND = match context.location.explicit {
      Some(explicit) => get_slice_int(8, explicit.operand, 0),
      None() => 0xFF,
    },
    FAULT_EA_VALID = 0b1,
    FAULT_LINEAR_VALID = if is_some(linear) then 0b1 else 0b0,
    ACCESS_SIZE = PAGE_ERROR_CODE_ACCESS_SIZE_bits(access_size(context))].bits,
  FAULT_EA = context.location.offset,
  FAULT_LINEAR = match linear {
    Some(address) => address,
    None() => sail_zeros(64),
  },
  EVENT_AUX = sail_zeros(64),
}

// An event of the checks of an access, raised with the payload of the access. An event of the page frame type takes
// the page error code of the access, with the WALK_LEVEL of the payload that it was raised with.
val raise_access_event : forall ('a : Type). (event, FRAME_payload, access_context, option(bits(64))) -> 'a
function raise_access_event(raised, found, context, linear) =
  if event_frame_type(raised) == FRAME_TYPE_PAGE then
    raise_event_payload(raised, page_payload(context, linear, Mk_PAGE_ERROR_CODE(found.ERROR_CODE)[WALK_LEVEL]))
  else raise_event_payload(raised, found)

// The linear address of an access, after the segment range and wraparound check and the canonical check of each byte.
val checked_linear : forall 'k, 'k > 0. (access_context, int('k)) -> bits(64)
function checked_linear(context, bytes) = {
  let linear : bits(64) = try segment_linear_address(context.location, bytes) catch {
    Event(raised, found) => raise_access_event(raised, found, context, None()),
  };
  if PTCR[PE] == 0b1 then
    foreach (byte from 0 to bytes - 1)
      if not(canonical(linear_byte(linear, byte))) then
        raise_event_payload(NONCANONICAL_ADDRESS, page_payload(context, Some(linear), 0b000));
  linear
}

// The translation of each byte of an access of the given kind at a checked linear address. The list holds the last
// byte first.
val translate_bytes : forall 'k, 'k > 0. (bits(64), int('k), access_kind, bool) -> list(translation)
function translate_bytes(linear, bytes, kind, user) = {
  var found : list(translation) = [||];
  foreach (byte from 0 to bytes - 1) found = translate_byte(linear_byte(linear, byte), kind, user) :: found;
  found
}

// Whether a translated byte is MMIO: its leaf gives the MMIO class, or it is a device address without paging.
val mmio_byte : translation -> bool
function mmio_byte(one) = one.mmio_class | (not(one.paged) & device(one.physical))

// The physical memory class check of the translated bytes of an access: a normal-class leaf to a device address raises
// MEMORY_TYPE_FAULT. The result is true for an MMIO access.
val mmio_access : list(translation) -> bool
function mmio_access(found) = {
  var mmio : bool = false;
  var normal_to_device : bool = false;
  var rest = found;
  while not(is_empty(rest)) do {
    match rest {
      one :: others => {
        if mmio_byte(one) then mmio = true;
        if one.paged & not(one.mmio_class) & device(one.physical) then normal_to_device = true;
        rest = others
      },
      [||] => (),
    }
  };
  if normal_to_device then raise_event(MEMORY_TYPE_FAULT);
  mmio
}

// The translation of each byte of an access at its checked linear address, the last byte first.
val checked_translations : forall 'k, 'k > 0. (access_context, bits(64), int('k), access_kind) -> list(translation)
function checked_translations(context, linear, bytes, kind) =
  try translate_bytes(linear, bytes, kind, context.user) catch {
    Event(raised, payload) => raise_access_event(raised, payload, context, Some(linear)),
  }

// The physical memory class check of the translated bytes of an access. The result is true for an MMIO access.
val checked_class : (access_context, bits(64), list(translation)) -> bool
function checked_class(context, linear, found) =
  try mmio_access(found) catch {
    Event(raised, payload) => raise_access_event(raised, payload, context, Some(linear)),
  }

// An access after every check: the linear address of its first byte, whether it is MMIO, and the translation of each
// byte, the last byte first.
struct checked_access = {
  linear : bits(64),
  mmio : bool,
  translations : list(translation),
}

// The checks of an access of the given kind, whose events report the context. MMIO allows one load or one store of 1,
// 2, 4 or 8 bytes, and no access of a repeat iteration, as the Physical Memory Classes and MMIO section gives.
val check_access : forall 'k, 'k > 0. (access_context, int('k), access_kind) -> checked_access
function check_access(context, bytes, kind) = {
  let linear = checked_linear(context, bytes);
  let found = checked_translations(context, linear, bytes, kind);
  let mmio = checked_class(context, linear, found);
  if mmio & ((kind != ACCESS_LOAD & kind != ACCESS_STORE) | not(bytes == 1 | bytes == 2 | bytes == 4 | bytes == 8)
             | REPEAT_CONTROL[ACTIVE] == 0b1)
  then raise_event_payload(UNSUPPORTED_MMIO_OPERATION, page_payload(context, Some(linear), 0b000));
  let aligned = unsigned(context.location.offset) % bytes == 0;
  if mmio & not(aligned) then raise_event_payload(MMIO_ALIGNMENT_FAULT, page_payload(context, Some(linear), 0b000));
  struct {linear = linear, mmio = mmio, translations = found}
}

// The trigger evaluation of an access after its checks, as the Matching section of the Debug Events and Triggers
// chapter gives: a load reads, a store writes and an atomic access does both. An instruction fetch takes no part.
val watch_access : forall 'k, 'k > 0. (address, bits(64), int('k), access_kind, bool, bool) -> unit
function watch_access(location, linear, bytes, kind, user, mmio) = {
  let (reads, writes) : (bool, bool) = match kind {
    ACCESS_LOAD => (true, false),
    ACCESS_STORE => (false, true),
    ACCESS_ATOMIC => (true, true),
    ACCESS_FETCH => (false, false),
  };
  let memory_operand : option(int) = match location.explicit {
    Some(explicit) => Some(explicit.memory_operand),
    None() => None(),
  };
  if reads | writes then data_trigger(location.offset, linear, bytes, reads, writes, user, mmio, memory_operand)
}

// The translation of each byte of an access of the given kind, after every check of the access and its trigger
// evaluation. The list holds the last byte first.
val translate_access : forall 'k, 'k > 0. (address, int('k), access_kind, bool) -> list(translation)
function translate_access(location, bytes, kind, user) = {
  let checked = check_access(access_context_of(location, bytes, kind, user), bytes, kind);
  watch_access(location, checked.linear, bytes, kind, user, checked.mmio);
  checked.translations
}

// The translation of an access that the instruction does not make, with every check of that access: the address that
// WAKE resolves and the block of a cache-maintenance operation. It takes no part in trigger matching, and its events
// report no access.
val translate_without_access : forall 'k, 'k > 0. (address, int('k), access_kind, bool) -> list(translation)
function translate_without_access(location, bytes, kind, user) = {
  let context = {access_context_of(location, bytes, kind, user) with access = PAGE_ERROR_CODE_ACCESS_NONE};
  check_access(context, bytes, kind).translations
}

// The translation of an access that MMIO does not allow, after every check of the access and its trigger evaluation:
// the read of an operand that its instruction also writes, and the access of an element of a vector instruction. An
// MMIO access raises UNSUPPORTED_MMIO_OPERATION after the physical memory class check.
val translate_without_mmio : forall 'k, 'k > 0. (address, int('k), access_kind, bool) -> list(translation)
function translate_without_mmio(location, bytes, kind, user) = {
  let context = access_context_of(location, bytes, kind, user);
  let linear = checked_linear(context, bytes);
  let found = checked_translations(context, linear, bytes, kind);
  if checked_class(context, linear, found) then raise_event_payload(UNSUPPORTED_MMIO_OPERATION, page_payload(context, Some(linear), 0b000));
  watch_access(location, linear, bytes, kind, user, false);
  found
}

// The translation of an access that must be aligned: an atomic access, a state record, or an access whose instruction
// requires its alignment. An offset that is not a multiple of alignment raises ALIGNMENT_FAULT after the other checks
// of the access, with the MMIO alignment, as the Physical Memory Classes and MMIO section gives.
val translate_aligned : forall 'k, 'k > 0. (address, int('k), int, access_kind, bool) -> list(translation)
function translate_aligned(location, bytes, alignment, kind, user) = {
  let context = access_context_of(location, bytes, kind, user);
  let checked = check_access(context, bytes, kind);
  if unsigned(location.offset) % alignment != 0 then
    raise_event_payload(ALIGNMENT_FAULT, page_payload(context, Some(checked.linear), 0b000));
  watch_access(location, checked.linear, bytes, kind, user, checked.mmio);
  checked.translations
}

// The physical address of the first byte of an access whose translations list the last byte first.
val start_physical : list(translation) -> bits(64)
function start_physical(translations) = match translations {
  [||] => {
    assert(false, "an access has at least one byte");
    sail_zeros(64)
  },
  [|only|] => only.physical,
  _ :: rest => start_physical(rest),
}

// The bytes of an access whose translations are the list, the last byte first. An MMIO access is one bus operation of
// its bytes, as the Physical Memory Classes and MMIO section gives. During the evaluation of the triggers it does not
// reach the device and reads 0.
val physical_read : forall 'n, 'n >= 0. (int('n), list(translation)) -> bits(8 * 'n)
function physical_read(bytes, translations) = match translations {
  last :: _ if mmio_byte(last) => {
    assert(bytes > 0);
    if trigger_trial then sail_zeros(8 * bytes) else emulator_read(64, start_physical(translations), bytes)
  },
  _ => {
    var value : bits(8 * 'n) = sail_zeros(8 * bytes);
    var rest = translations;
    var byte : int = bytes - 1;
    while not(is_empty(rest)) do {
      match rest {
        one :: others => {
          value = set_slice_bits(8 * bytes, 8, value, 8 * byte, physical_read_byte(one.physical));
          byte = byte - 1;
          rest = others
        },
        [||] => (),
      }
    };
    value
  },
}

// A store through the translations: D in each leaf first, then the bytes, or one bus operation of an MMIO access.
// During the evaluation of the triggers a store writes nothing.
val physical_write : forall 'n, 'n >= 0. (int('n), list(translation), bits(8 * 'n)) -> unit
function physical_write(bytes, translations, value) = if not(trigger_trial) then {
  var rest = translations;
  while not(is_empty(rest)) do {
    match rest {
      one :: others => {
        if one.paged then descriptor_write(one.leaf, [Mk_PAGE_TABLE_LEAF(descriptor_read(one.leaf)) with D = 0b1].bits);
        rest = others
      },
      [||] => (),
    }
  };
  match translations {
    last :: _ if mmio_byte(last) => {
      assert(bytes > 0);
      let _ = emulator_write(64, start_physical(translations), bytes, value);
      ()
    },
    _ => {
      rest = translations;
      var byte : int = bytes - 1;
      while not(is_empty(rest)) do {
        match rest {
          one :: others => {
            physical_write_byte(one.physical, slice(value, 8 * byte, 8));
            byte = byte - 1;
            rest = others
          },
          [||] => (),
        }
      }
    },
  }
}

val read_memory : forall 'n, operand_width('n). (implicit('n), address) -> bits('n)
function read_memory(width, location) = {
  let bytes = byte_count(width);
  physical_read(bytes, translate_access(location, bytes, ACCESS_LOAD, user_domain()))
}

// A read of a memory operand that its instruction requires to be naturally aligned.
$[sail_helper "Memory"]
val read_aligned_memory : forall 'n, operand_width('n). (implicit('n), address) -> bits('n)
function read_aligned_memory(width, location) = {
  let bytes = byte_count(width);
  physical_read(bytes, translate_aligned(location, bytes, bytes, ACCESS_LOAD, user_domain()))
}

// A read of memory that MMIO does not allow: the read of a memory operand that its instruction also writes, or of a
// memory operand of a vector instruction.
val read_memory_without_mmio : forall 'n, operand_width('n). (implicit('n), address) -> bits('n)
function read_memory_without_mmio(width, location) = {
  let bytes = byte_count(width);
  physical_read(bytes, translate_without_mmio(location, bytes, ACCESS_LOAD, user_domain()))
}

// A write of a memory operand of a vector instruction, which MMIO does not allow.
val write_memory_without_mmio : forall 'n, operand_width('n). (address, bits('n)) -> unit
function write_memory_without_mmio(location, value) = {
  let bytes = byte_count(length(value));
  physical_write(bytes, translate_without_mmio(location, bytes, ACCESS_STORE, user_domain()), value)
}

val write_memory : forall 'n, operand_width('n). (address, bits('n)) -> unit
function write_memory(location, value) = {
  let bytes = byte_count(length(value));
  physical_write(bytes, translate_access(location, bytes, ACCESS_STORE, user_domain()), value)
}

// An entry address is 16-byte aligned, and an instruction fetch of its byte through ECS passes every check of the
// access, so the linear address is canonical while PTCR.PE is 1.
val valid_entry_address : bits(64) -> bool
function valid_entry_address(entry) = {
  if entry[3 .. 0] != 0x0 then false
  else {
    let location : address = implicit_location(ref ECS, entry);
    try {
      let _ = translate_access(location, 1, ACCESS_FETCH, false);
      true
    } catch {
      Event(_, _) => false,
    }
  }
}

// The translations that a TLB invalidation removes from the TLB of the logical processor, and the translation results
// in progress that it discards, as the TLBs section gives: every entry; the entries that are not global of an ASID; the
// entries whose leaf-aligned range contains a linear address and that are global or of a context; the entries that are
// not global of the untagged context of AE 0; the entries that a PTCR.TT value produced. The context of an entry that
// is not global is its ASID, or None for the untagged context.
union tlb_invalidation = {
  TLB_ALL : unit,
  TLB_ASID : bits(16),
  TLB_PAGE : (bits(64), option(bits(16))),
  TLB_UNTAGGED : unit,
  TLB_FORMAT : bits(3),
}

instantiation sail_tlbi with 'tlbi = tlb_invalidation

// A TLB invalidation of the instruction. During the evaluation of the triggers it has no effect.
val tlb_invalidate : tlb_invalidation -> unit
function tlb_invalidate(invalidation) = if not(trigger_trial) then sail_tlbi(invalidation)

// The context that the entries that are not global have under the current ASCR.
val current_tlb_context : unit -> option(bits(16))
function current_tlb_context() = if ASCR[AE] == 0b1 then Some(ASCR[ASID]) else None()

$[sail_helper "Memory System"]
val invalidate_all : unit -> unit
function invalidate_all() = tlb_invalidate(TLB_ALL())

$[sail_helper "Memory System"]
val invalidate_asid : bits(16) -> unit
function invalidate_asid(asid) = tlb_invalidate(TLB_ASID(asid))

$[sail_helper "Memory System"]
val invalidate_page : bits(64) -> unit
function invalidate_page(linear) = tlb_invalidate(TLB_PAGE(linear, current_tlb_context()))

$[sail_helper "Memory System"]
val invalidate_untagged : unit -> unit
function invalidate_untagged() = tlb_invalidate(TLB_UNTAGGED())

$[sail_helper "Memory System"]
val invalidate_format : bits(3) -> unit
function invalidate_format(selector) = tlb_invalidate(TLB_FORMAT(selector))

// The locality of a prefetch hint: data that the program uses again, or data that it uses once.
enum prefetch_locality = {PREFETCH_TEMPORAL, PREFETCH_NON_TEMPORAL}

// A prefetch hint for the byte at a memory location. The implementation can fetch the data into its caches or ignore
// the hint. The hint makes no access: it translates no address, raises no event and changes no register or memory
// value.
$[sail_helper "Memory System"]
val prefetch : (prefetch_locality, address) -> unit
function prefetch(_, _) = ()

// The current translation of a linear address, as a query that accesses no translated byte, checks no permission and
// changes no descriptor and no TLB entry: with paging enabled, the canonical check and then the walk; with paging
// disabled, the PABITS check. A failed check gives None.
$[sail_helper "Address Translation"]
val query_translation : bits(64) -> option(bits(64))
function query_translation(linear) =
  try {
    if PTCR[PE] == 0b1 then (if canonical(linear) then Some(walk(linear, None()).physical) else None())
    else if representable(unsigned(linear)) then Some(linear)
    else None()
  } catch {
    Event(_, _) => None(),
  }

// The level of a page-table level number from 1 (L1) through 4 (L4).
val page_table_level : bits(64) -> PAGE_TABLE_LEVEL
function page_table_level(number) = match number {
  0x0000000000000001 => PAGE_TABLE_LEVEL_L1,
  0x0000000000000002 => PAGE_TABLE_LEVEL_L2,
  0x0000000000000003 => PAGE_TABLE_LEVEL_L3,
  _ => PAGE_TABLE_LEVEL_L4,
}

// The raw descriptor of the requested level that the walk of a linear address selects, as PTQUERY gives, and 1 when it
// is structurally valid under the layout that its T bit selects. The walk ignores PE, checks no permission and writes no
// descriptor. An unreported format, a noncanonical address, a level above the root of the format, or an entry before the
// requested level that is not a valid table pointer makes the query unsuccessful, with 0 and 0.
$[sail_helper "Address Translation"]
val query_page_table_entry : (bits(64), bits(64)) -> (bits(64), bits(1))
function query_page_table_entry(linear, requested) = {
  let unsuccessful : (bits(64), bits(1)) = (sail_zeros(64), 0b0);
  if not(translation_format_reported(PTCR[TT])) then return unsuccessful;
  if not(canonical(linear)) then return unsuccessful;
  let target = page_table_level(requested);
  var level = PAGE_TABLE_root(paging_format());
  if PAGE_TABLE_index_lsb(target) > PAGE_TABLE_index_lsb(level) then return unsuccessful;
  var table = unsigned(PTCR[ROOT_PAGE]) * pow2(14);
  var result = unsuccessful;
  var searching : bool = true;
  while searching do {
    let index = (unsigned(linear) / pow2(PAGE_TABLE_index_lsb(level))) % pow2(PAGE_TABLE_index_bits(level));
    let value = descriptor_read(table + 8 * index);
    if level == target then {
      let valid = value[0] == bitone
        & (if value[1] == bitone then valid_table_pointer(value, level) else valid_leaf(value, level));
      result = (value, if valid then 0b1 else 0b0);
      searching = false
    } else if value[0] == bitzero | value[1] == bitzero | not(valid_table_pointer(value, level)) then searching = false
    else match PAGE_TABLE_level_below(level) {
      Some(lower) => {
        let pointer = Mk_PAGE_TABLE_TABLE(value);
        table = unsigned(pointer[NEXT_TABLE]) * pow2(12);
        level = lower
      },
      None() => searching = false,
    }
  };
  result
}

// The check of a value that an instruction writes to a segment register: a value that is not a valid segment value
// raises INVALID_CONTROL_VALUE.
$[sail_helper "Address Translation"]
val require_valid_segment : bits(64) -> unit
function require_valid_segment(value) =
  if not(valid_segment(Mk_SEGMENT_value(value))) then raise_event(INVALID_CONTROL_VALUE)
