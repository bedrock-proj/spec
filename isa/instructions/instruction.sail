// The instruction that executes: its fetch from the instruction stream at PC and its length, which its decode gives.

// The encoded length in bytes of the instruction that executes.
register instruction_bytes : int

// The address of the instruction that executes next. While an instruction executes, PC is its own address; the step
// sets next_pc to the address of the following instruction before the instruction executes, and PC takes next_pc after
// it.
register next_pc : bits(64)

// The privilege check of an instruction whose Privilege is supervisor, as the Privilege Modes section of the
// Privileged Execution chapter gives.
val require_supervisor : unit -> unit
function require_supervisor() = if STATUS[PM] == 0b0 then raise_event(PRIVILEGE_VIOLATION)

$[sail_helper "Instructions"]
val set_next_pc : bits(64) -> unit
function set_next_pc(address) = next_pc = address

$[sail_helper "Instructions"]
val next_instruction_address : unit -> bits(64)
function next_instruction_address() = PC + get_slice_int(64, instruction_bytes, 0)

// The record of the instruction at PC: byte 0 first, then every byte of its encoded length, each through CS with the
// fetch checks of every byte before any byte is used. Bytes past its encoded length are 0.
val fetch : unit -> instruction_record
function fetch() = {
  let start : address = struct {segment = ref CS, offset = PC};
  let byte0 : bits(8) = physical_read(1, translate_access(start, 1, ACCESS_FETCH, user_domain()));
  let 'length = instruction_length(byte0);
  assert('length > 0 & 8 * 'length <= sizeof(instruction_record_bits));
  instruction_bytes = length;
  sail_zero_extend(physical_read(length, translate_access(start, length, ACCESS_FETCH, user_domain())), sizeof(instruction_record_bits))
}

// The instruction at PC: its fetch, its decode, then the checks that each unit makes of the fetched instruction.
val fetch_instruction : unit -> instruction
function fetch_instruction() = {
  let next = decode(fetch());
  fetched(next);
  next
}
