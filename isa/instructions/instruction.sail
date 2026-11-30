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

// The check of a segment value that a control transfer or a write gives to a segment register, as the Segment format
// gives: a reserved value raises INVALID_CONTROL_VALUE.
$[sail_helper "Address Translation"]
val require_valid_segment : bits(64) -> unit
function require_valid_segment(value) =
  if not(valid_segment(Mk_SEGMENT_value(value))) then raise_event(INVALID_CONTROL_VALUE)

$[sail_helper "Instructions"]
val set_next_pc : bits(64) -> unit
function set_next_pc(address) = next_pc = address

$[sail_helper "Instructions"]
val next_instruction_address : unit -> bits(64)
function next_instruction_address() = PC + get_slice_int(64, instruction_bytes, 0)

// The record of the instruction at address and its encoded length: byte 0 first, then every byte of its encoded length,
// each through CS with the fetch checks of every byte before any byte is used. Bytes past its encoded length are 0.
val fetch_record : bits(64) -> (instruction_record, int)
function fetch_record(address) = {
  let start : address = struct {segment = ref CS, offset = address};
  let byte0 : bits(8) = physical_read(1, translate_access(start, 1, ACCESS_FETCH, user_domain()));
  let 'length = instruction_length(byte0);
  assert('length > 0 & 8 * 'length <= sizeof(instruction_record_bits));
  let bytes = physical_read(length, translate_access(start, length, ACCESS_FETCH, user_domain()));
  (sail_zero_extend(bytes, sizeof(instruction_record_bits)), length)
}

// The instruction at PC: its fetch, its decode, then the checks that each unit makes of the fetched instruction.
val fetch_instruction : unit -> instruction
function fetch_instruction() = {
  let (record, length) = fetch_record(PC);
  instruction_bytes = length;
  let next = decode(record);
  fetched(next);
  next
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
