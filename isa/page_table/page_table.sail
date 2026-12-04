// Paging: the walk of the page-table hierarchy that PTCR selects.

// The lowest layer: physical memory of the emulator that the Sail C runtime gives.
val emulator_read_mem = impure "emulator_read_mem" : forall 'n 'addrsize, 'n >= 0 & 'addrsize in {32, 64}.
  (int('addrsize), bits('addrsize), int('n)) -> bits(8 * 'n)
val emulator_write_mem = impure "emulator_write_mem" : forall 'n 'addrsize, 'n > 0 & 'addrsize in {32, 64}.
  (int('addrsize), bits('addrsize), int('n), bits(8 * 'n)) -> bool

val physical_read : forall 'n, 'n >= 0. (bits(64), int('n)) -> bits(8 * 'n)
function physical_read(address, n) = emulator_read_mem(64, address, n)

val physical_write : forall 'n, 'n > 0. (bits(64), int('n), bits(8 * 'n)) -> unit
function physical_write(address, n, value) = {
  let _ : bool = emulator_write_mem(64, address, n, value);
  ()
}

bitfield leaf_descriptor : bits(64) = {
  PFN : 55 .. 14,
  CP : 13 .. 12,
  SW : 11 .. 10,
  D : 8,
  A : 7,
  G : 6,
  U : 5,
  AM : 4 .. 2,
  T : 1,
  P : 0,
}

bitfield table_descriptor : bits(64) = {
  NEXT_TABLE : 55 .. 12,
  SW : 11 .. 10,
  A : 7,
  U : 5,
  X : 4,
  W : 3,
  R : 2,
  T : 1,
  P : 0,
}

let leaf_reserved : bits(64) = 0xFF00000000000200
let table_reserved : bits(64) = 0xFF00000000000340

// The permission that an access needs, and the permission that a walk gives.
struct permissions = {
  read : bool,
  write : bool,
  execute : bool,
  user : bool,
}

let all_permissions : permissions = struct {read = true, write = true, execute = true, user = true}

val permits : (permissions, permissions) -> bool
function permits(given, needed) =
  (not_bool(needed.read) | given.read) & (not_bool(needed.write) | given.write)
  & (not_bool(needed.execute) | given.execute) & (not_bool(needed.user) | given.user)

// The permissions and the access class of a leaf AM value.
val am_permissions : bits(3) -> (bool, bool, bool, bool)
function am_permissions(am) = match am {
  0b000 => (true, false, false, false),
  0b001 => (false, true, false, false),
  0b010 => (false, false, true, false),
  0b011 => (true, true, false, false),
  0b100 => (true, false, true, false),
  0b101 => (true, false, false, true),
  0b110 => (false, true, false, true),
  0b111 => (true, true, false, true),
}

// The leaf of a completed walk.
struct translation = {
  physical : bits(64),
  leaf_bytes : int,
  leaf_address : bits(64),
  mmio_class : bool,
}

union walk_result = {
  Walk_complete : translation,
  Walk_fault : (exception_kind, range(1, 4)),
}

val root_level : paging_format -> range(3, 4)
function root_level(f) = match f {
  LA45 => 3,
  LA56 => 4,
}

val paging_format : unit -> paging_format
function paging_format() = match tt_format(PTCR[TT]) {
  Some(f) => f,
  None() => model_error("PTCR.PE is 1 with a reserved TT value"),
}

// Each bit above the root index equals the top bit of the root index.
val is_canonical : bits(64) -> bool
function is_canonical(linear) = match paging_format() {
  LA45 => linear[63 .. 44] == sail_zeros(20) | linear[63 .. 44] == sail_ones(20),
  LA56 => linear[63 .. 55] == sail_zeros(9) | linear[63 .. 55] == sail_ones(9),
}

// The index field and the leaf offset width of a level.
val level_index : (range(1, 4), bits(64)) -> int
function level_index(level, linear) = match level {
  4 => unsigned(linear[55 .. 45]),
  3 => unsigned(linear[44 .. 34]),
  2 => unsigned(linear[33 .. 23]),
  _ => unsigned(linear[22 .. 14]),
}

val leaf_offset_bits : range(1, 4) -> int
function leaf_offset_bits(level) = match level {
  4 => 45,
  3 => 34,
  2 => 23,
  _ => 14,
}

// The size in bytes of the table object of the level below a table-pointer descriptor at the level.
val next_table_bytes : range(1, 4) -> int
function next_table_bytes(level) = if level == 2 then 4096 else 16384

val fits_pabits : int -> bool
function fits_pabits(address) = address < pow2(pabits)

// Walks from the root of the format that PTCR.TT selects. The walk completes the checks of one level before it
// reads the descriptor of the next level.
val walk : (bits(64), permissions) -> walk_result
function walk(linear, needed) = {
  var level : range(1, 4) = root_level(paging_format());
  var table : int = unsigned(PTCR[ROOT_PAGE]) * 16384;
  var given : permissions = all_permissions;
  var result : option(walk_result) = None();
  while is_none(result) do {
    let address = wrap64(table + 8 * level_index(level, linear));
    let descriptor = physical_read(address, 8);
    if descriptor[0] == 0b0 then result = Some(Walk_fault(PAGE_NOT_PRESENT, level))
    else if descriptor[1] == 0b1 then {
      let t = Mk_table_descriptor(descriptor);
      let next = unsigned(t[NEXT_TABLE]) * 4096;
      let malformed = (descriptor & table_reserved) != sail_zeros(64) | not_bool(fits_pabits(next)) | level == 1
        | (t[R] == 0b0 & t[W] == 0b0 & t[X] == 0b0) | fmod_int(next, next_table_bytes(level)) != 0;
      given = struct {
        read = given.read & t[R] == 0b1,
        write = given.write & t[W] == 0b1,
        execute = given.execute & t[X] == 0b1,
        user = given.user & t[U] == 0b1,
      };
      if malformed then result = Some(Walk_fault(MALFORMED_PAGE_TABLE_ENTRY, level))
      else if not_bool(permits(given, needed)) then result = Some(Walk_fault(PAGE_PERMISSION_VIOLATION, level))
      else {
        table = next;
        level = if level == 4 then 4 - 1 else if level == 3 then 3 - 1 else 1
      }
    } else {
      let l = Mk_leaf_descriptor(descriptor);
      let base = unsigned(l[PFN]) * 16384;
      let offset_bits = leaf_offset_bits(level);
      let malformed = (descriptor & leaf_reserved) != sail_zeros(64) | not_bool(fits_pabits(base))
        | fmod_int(base, pow2(offset_bits)) != 0;
      let (read, write, execute, mmio_class) = am_permissions(l[AM]);
      given = struct {
        read = given.read & read,
        write = given.write & write,
        execute = given.execute & execute,
        user = given.user & l[U] == 0b1,
      };
      if malformed then result = Some(Walk_fault(MALFORMED_PAGE_TABLE_ENTRY, level))
      else if not_bool(permits(given, needed)) then result = Some(Walk_fault(PAGE_PERMISSION_VIOLATION, level))
      else result = Some(Walk_complete(struct {
        physical = wrap64(base + fmod_int(unsigned(linear), pow2(offset_bits))),
        leaf_bytes = pow2(offset_bits),
        leaf_address = address,
        mmio_class,
      }))
    }
  };
  match result {
    Some(r) => r,
    None() => model_error("the walk ended without a result"),
  }
}

// Sets A in a descriptor with a conditional write of the complete descriptor that keeps every other field.
val set_descriptor_bit : (bits(64), range(0, 63)) -> unit
function set_descriptor_bit(address, bit) = {
  let descriptor = physical_read(address, 8);
  if descriptor[bit] == 0b0 then physical_write(address, 8, descriptor | sail_shiftleft(0x0000000000000001, bit))
}
