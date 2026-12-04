// Instruction fetch, the opcode spaces and the decode checks of the Encoding chapter.

enum opcode_space = {EXTRASHORT, SHORT, MEDIUM, LONG, EXTRALONG, XXLONG, CUSTOM}

val opcode_space_bytes : opcode_space -> range(1, 6)
function opcode_space_bytes(space) = match space {
  EXTRASHORT => 1,
  SHORT => 2,
  MEDIUM => 3,
  LONG => 4,
  EXTRALONG => 5,
  XXLONG => 6,
  CUSTOM => 5,
}

// The extended opcode space that a class value selects.
val class_space : bits(8) -> opcode_space
function class_space(c) = {
  let v = unsigned(c);
  if v <= 239 then MEDIUM
  else if v <= 251 then LONG
  else if v <= 253 then EXTRALONG
  else if v == 254 then XXLONG
  else CUSTOM
}

// The record of the instruction in progress, byte 0 first.
register record_bytes : vector(17, bits(8))
register record_length : range(1, 17) = 1
register payload_cursor : int = 0

val record_byte : int -> bits(8)
function record_byte(k) = {
  assert(0 <= k & k < 17, "a record byte");
  record_bytes[k]
}

// The decode checks of the Decode Results section, in its order. A check records its failure and gives a value of
// its type, and decode raises the event of the first failure in this order.
enum decode_check = {
  Check_unavailable,
  Check_field_value,
  Check_compact_selector,
  Check_truncated,
  Check_descriptor,
  Check_operand_relation,
}

val decode_check_rank : decode_check -> int
function decode_check_rank(c) = match c {
  Check_unavailable => 5,
  Check_field_value => 6,
  Check_compact_selector => 7,
  Check_truncated => 8,
  Check_descriptor => 9,
  Check_operand_relation => 10,
}

register decode_failure : option((int, exception_kind)) = None()

val decode_fail : (decode_check, exception_kind) -> unit
function decode_fail(check, kind) = {
  let rank = decode_check_rank(check);
  match decode_failure {
    Some((earlier, _)) => if rank < earlier then decode_failure = Some((rank, kind)),
    None() => decode_failure = Some((rank, kind)),
  }
}

// A CPUID predicate that the form requires.
val require_feature : bool -> unit
function require_feature(available) =
  if not_bool(available) then decode_fail(Check_unavailable, UNAVAILABLE_INSTRUCTION_EXTENSION)

// A field value that its operand does not allow.
val require_field : bool -> unit
function require_field(allowed) = if not_bool(allowed) then decode_fail(Check_field_value, RESERVED_INSTRUCTION_ENCODING)

// Two operands that must differ.
val require_different : bool -> unit
function require_different(differ) =
  if not_bool(differ) then decode_fail(Check_operand_relation, INVALID_OPERAND_RELATION)

// Reads the next payload of n bytes, little-endian. A payload past the encoded length is a truncated instruction.
val take_payload : forall 'n, 'n in {1, 2, 4, 8}. int('n) -> bits(8 * 'n)
function take_payload(n) = {
  var value : bits(8 * 'n) = sail_zeros(8 * n);
  if payload_cursor + n > record_length then decode_fail(Check_truncated, TRUNCATED_INSTRUCTION)
  else foreach (i from 0 to n - 1) {
    value = value | sail_shiftleft(sail_zero_extend(record_byte(payload_cursor + i), 8 * n), 8 * i)
  };
  payload_cursor = payload_cursor + n;
  value
}

// Reads an extended EA descriptor of 1 or 2 bytes as a bit string from bit 7 of its first byte.
val take_descriptor : range(1, 2) -> bits(16)
function take_descriptor(n) = {
  var value : bits(16) = sail_zeros(16);
  if payload_cursor + n > record_length then decode_fail(Check_truncated, TRUNCATED_INSTRUCTION)
  else if n == 1 then value = sail_zero_extend(record_byte(payload_cursor), 16)
  else value = record_byte(payload_cursor) @ record_byte(payload_cursor + 1);
  payload_cursor = payload_cursor + n;
  value
}

// A signed payload of a width in bits, sign-extended to 64 bits. The 64-bit payload adds its bits as they are.
val take_signed : range(0, 64) -> bits(64)
function take_signed(width) = match width {
  0 => sail_zeros(64),
  8 => sail_sign_extend(take_payload(1), 64),
  16 => sail_sign_extend(take_payload(2), 64),
  32 => sail_sign_extend(take_payload(4), 64),
  64 => take_payload(8),
  _ => model_error("a payload width that no form has"),
}

val take_unsigned : range(0, 64) -> bits(64)
function take_unsigned(width) = match width {
  0 => sail_zeros(64),
  8 => sail_zero_extend(take_payload(1), 64),
  16 => sail_zero_extend(take_payload(2), 64),
  32 => sail_zero_extend(take_payload(4), 64),
  64 => take_payload(8),
  _ => model_error("a payload width that no form has"),
}

// The instruction fetch of a record of n bytes at PC, through CS. Every byte passes the checks of an instruction
// fetch before decode.
val fetch_bytes : range(1, 17) -> unit
function fetch_bytes(n) = {
  let location = locate_memory(struct {
    ea = PC, bytes = n, segment = SEG_CS, access = Execute_access, operand = implicit_operand, alignment = 0,
  });
  foreach (k from 0 to n - 1) record_bytes[k] = memory_read_byte(location, k);
  record_length = n
}

// Fetches the record, checks its length and gives its opcode space and the bits of the space after the framing.
val fetch_record : unit -> (opcode_space, bits(42))
function fetch_record() = {
  decode_failure = None();
  fetch_bytes(1);
  let b0 = record_bytes[0];
  if b0[7] == 0b0 then (EXTRASHORT, sail_zero_extend(b0[6 .. 0], 42))
  else if b0[6] == 0b0 then {
    fetch_bytes(2);
    (SHORT, sail_zero_extend(b0[5 .. 0] @ record_bytes[1], 42))
  } else {
    let l = unsigned(b0[5 .. 2]);
    let length : range(3, 17) = if l == 15 then raise(INVALID_OPCODE) else 3 + l;
    fetch_bytes(length);
    let space = class_space(b0[1 .. 0] @ record_bytes[1][7 .. 2]);
    let space_bytes = opcode_space_bytes(space);
    if record_length < space_bytes then raise(TRUNCATED_INSTRUCTION);
    payload_cursor = space_bytes;
    var bits : bits(42) = sail_zero_extend(b0[1 .. 0], 42);
    foreach (k from 1 to space_bytes - 1) bits = sail_shiftleft(bits, 8) | sail_zero_extend(record_byte(k), 42);
    (space, bits)
  }
}

// The address of the instruction that follows the instruction in progress.
val following_pc : unit -> bits(64)
function following_pc() = wrap64(unsigned(PC) + record_length)
