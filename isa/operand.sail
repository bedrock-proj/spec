// Operands: where an operand is, its evaluation, and its reads and writes. An extension adds its register groups
// and the operands of its own.

scattered union register_location
union clause register_location = Location_gpr : gpr_index
union clause register_location = Location_sp : unit

val read_register_location : register_location -> bits(64)
scattered function read_register_location
function clause read_register_location(Location_gpr(r)) = read_gpr(r)
function clause read_register_location(Location_sp()) = read_sp()

// A write of a register value. A write of fewer bits zero-extends them to the width of the register.
val write_register_location : (register_location, bits(64)) -> unit
scattered function write_register_location
function clause write_register_location(Location_gpr(r), v) = write_gpr(r, v)
function clause write_register_location(Location_sp(), v) = write_sp(v)

// An operand that decode gives.
union operand = {
  Operand_register : register_location,
  Operand_ea : (ea_profile, ea_operand),
  Operand_value : bits(64),
}

// An operand after its evaluation.
scattered union located
union clause located = Located_register : register_location
union clause located = Located_memory : memory_location
union clause located = Located_value : bits(64)

// The evaluation of an EA operand: the address and its autoupdates, and the checks of its access.
val locate_ea : (ea_profile, ea_operand, access_type, int, bits(8)) -> located
scattered function locate_ea
function clause locate_ea(_, EA_immediate(v), _, _, _) = Located_value(v)
function clause locate_ea(profile, EA_memory(m), access, bytes, index) = {
  let (ea, segment) = ea_address(profile, m, bytes);
  let alignment = if access == Atomic_access then bytes else 0;
  Located_memory(locate_memory(struct {ea, bytes, segment, access, operand = index, alignment}))
}

// Evaluates an operand of an access of the given bytes. The index is the place of the operand in the syntax of the
// form, for the OPERAND field of an event.
val locate : (operand, access_type, int, bits(8)) -> located
function locate(op, access, bytes, index) = match op {
  Operand_register(r) => Located_register(r),
  Operand_value(v) => Located_value(v),
  Operand_ea(profile, e) => locate_ea(profile, e, access, bytes, index),
}

val read : forall 'b, 'b in {1, 2, 4, 8}. (located, int('b)) -> bits(8 * 'b)
function read(l, b) = match l {
  Located_register(r) => truncate(read_register_location(r), 8 * b),
  Located_memory(m) => memory_read(m, b),
  Located_value(v) => truncate(v, 8 * b),
  _ => model_error("a read of an operand that has no integer value"),
}

// The read of an operand that the instruction writes back. A memory operand is a read-modify-write access.
val read_for_update : forall 'b, 'b in {1, 2, 4, 8}. (located, int('b)) -> bits(8 * 'b)
function read_for_update(l, b) = {
  match l {
    Located_memory(m) => assert(m.request.access == Update_access, "the operand was located for an update"),
    _ => (),
  };
  read(l, b)
}

val write : forall 'b, 'b in {1, 2, 4, 8}. (located, int('b), bits(8 * 'b)) -> unit
function write(l, b, v) = match l {
  Located_register(r) => write_register_location(r, sail_zero_extend(v, 64)),
  Located_memory(m) => memory_write(m, b, v),
  _ => model_error("a write of an operand that cannot be written"),
}

// The target of a control transfer: a displacement from the address of the instruction, or an operand that holds
// the address at a size.
union control_target = {
  Target_relative : bits(64),
  Target_operand : (operation_size, operand),
}

// The target address. A register or memory target is read at its size and zero-extended to 64 bits.
val target_address : control_target -> bits(64)
function target_address(target) = match target {
  Target_relative(displacement) => wrap64(unsigned(PC) + unsigned(displacement)),
  Target_operand(size, op) => {
    let 'b = size_bytes(size);
    sail_zero_extend(read(locate(op, Read_access, b, 0x00), b), 64)
  },
}
