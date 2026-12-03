// The instruction that executes: its fetch from the instruction stream at PC and its length, which its decode gives,
// and the body of a repeat.

// The encoded length in bytes of the instruction that executes.
register instruction_bytes : int

// The address of the instruction that executes next. While an instruction executes, PC is its own address; the step
// sets next_pc to the address of the following instruction before the instruction executes, and PC takes next_pc after
// it.
register next_pc : bits(64)

// The privilege check of an instruction of a privilege, as the Privilege Modes section of the Privileged Execution
// chapter gives: a supervisor instruction in user mode raises PRIVILEGE_VIOLATION.
$[sail_helper "Instructions"]
val require_privilege : privilege -> unit
function require_privilege(required) = match required {
  PRIVILEGE_SUPERVISOR => if STATUS[PM] == 0b0 then raise_event(PRIVILEGE_VIOLATION),
  PRIVILEGE_UNPRIVILEGED => (),
}

$[sail_helper "Instructions"]
val set_next_pc : bits(64) -> unit
function set_next_pc(address) = next_pc = address

// Whether the executing instruction stays at its address with work left, as a gather or a scatter with a pending
// element does: its next execution continues the same trace unit, with the STATUS that the trace unit sampled at its
// start in continued_status. An event entry ends the trace unit.
register instruction_continues : bool = false
register continued_status : option(STATUS_value) = None()

$[sail_helper "Instructions"]
val continue_instruction : unit -> unit
function continue_instruction() = {
  set_next_pc(PC);
  instruction_continues = true
}

$[sail_helper "Instructions"]
val next_instruction_address : unit -> bits(64)
function next_instruction_address() = PC + get_slice_int(64, instruction_bytes, 0)

// The record of the instruction at address and its encoded length: byte 0 first, then every byte of its encoded length,
// each through CS with the fetch checks of every byte before any byte is used. Bytes past its encoded length are 0. A
// byte 0 whose length no encoding has gives the record of byte 0 alone, which the decode then rejects.
val fetch_record : bits(64) -> (instruction_record, int)
function fetch_record(address) = {
  let start : address = implicit_location(ref CS, address);
  let byte0 : bits(8) = physical_read(1, translate_access(start, 1, ACCESS_FETCH, user_domain()));
  let encoded : int = match encoded_length(byte0[7 .. 2]) {
    Some(length) => length,
    None() => 1,
  };
  let 'length = encoded;
  assert('length > 0 & 8 * 'length <= sizeof(instruction_record_bits));
  let bytes = physical_read(length, translate_access(start, length, ACCESS_FETCH, user_domain()));
  (sail_zero_extend(bytes, sizeof(instruction_record_bits)), length)
}

// The decode reads the encoded length from bits 7 through 2 of byte 0 (encoded_length), the opcode space from byte 0
// and bits 7 through 2 of byte 1 (opcode_space_of), and the payload layout of a form from its opcode space
// (layout_<form>). The properties below prove the first two against the Length and Opcode Space section of the
// Instruction Encoding chapter.

// Framing 0 is 1 byte, framing 10 is 2 bytes, and framing 11 is 3 + L bytes, where the largest L is invalid.
$[property ":query (~E assertion & A return & ~E match_failure & ~E overflow) | ~A assumption"]
private val prop_length_from_header : bits(6) -> bool
function prop_length_from_header(header) = {
  let expected : option(int) =
    if header[5] == bitzero then Some(1)
    else if header[4] == bitzero then Some(2)
    else if header[3 .. 0] == 0b1111 then None()
    else Some(3 + unsigned(header[3 .. 0]));
  match (encoded_length(header), expected) {
    (Some(n), Some(m)) => n == m,
    (None(), None()) => true,
    _ => false,
  }
}

// Every header with an encoded length selects an opcode space: the extrashort space for framing 0, the short space for
// framing 10, and an extended space for framing 11.
$[property ":query (~E assertion & A return & ~E match_failure & ~E overflow) | ~A assumption"]
private val prop_opcode_space_from_head : bits(14) -> bool
function prop_opcode_space_from_head(head) =
  match (encoded_length(head[13 .. 8]), opcode_space_of(head)) {
    (None(), _) => true,
    (Some(_), None()) => false,
    (Some(length), Some(OPCODE_SPACE_EXTRASHORT)) => length == 1,
    (Some(length), Some(OPCODE_SPACE_SHORT)) => length == 2,
    (Some(length), Some(_)) => length >= 3,
  }

// The instruction at PC: its fetch, the checks that each unit makes of the fetched bytes, then its decode.
val fetch_instruction : unit -> instruction
function fetch_instruction() = {
  let (record, length) = fetch_record(PC);
  instruction_bytes = length;
  fetched(record);
  decode(record)
}

// The repeat state beside REPEAT_CONTROL and REPEAT_PC, as the Repeat State section of the Repeated Scalar Execution
// chapter gives: the body that the start of the repeat decoded and the operand of the counter register. While a repeat is in progress, execute records the observed value of each iteration and its width in bits.
register repeat_body : option(fetched_instruction) = None()
register repeat_counter : option(operand(64)) = None()
register repeat_observed : bits(64)
register repeat_observed_bits : range(1, 64) = 64

val repeating : unit -> bool
function repeating() = REPEAT_CONTROL[ACTIVE] == 0b1

$[sail_helper "Repeat"]
val repeat_observe : forall 'n, 0 < 'n <= 64. bits('n) -> unit
function repeat_observe(value) = {
  repeat_observed = sail_zero_extend(value, 64);
  repeat_observed_bits = length(value)
}

// The body of a repeat: the instruction at address, fetched and decoded by the rules of an instruction fetch.
$[sail_helper "Repeat"]
val fetch_body : bits(64) -> fetched_instruction
function fetch_body(address) = {
  let (record, length) = fetch_record(address);
  struct {decoded = decode(record), bytes = length}
}
