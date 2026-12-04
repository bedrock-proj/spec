// Helpers of the Sail scenarios: the starting state, the placing of instruction bytes, and the checks.

register scenario_failures : int = 0

val check : (string, bool) -> unit
function check(name, ok) = if not_bool(ok) then {
  print_endline(concat_str("FAIL ", name));
  scenario_failures = scenario_failures + 1
}

// A supervisor-mode logical processor with paging disabled, open segments, and PC at 0x1000.
val reset_state : unit -> unit
function reset_state() = {
  foreach (i from 0 to 15) GENERAL[i] = sail_zeros(64);
  SP = sail_zeros(64);
  PC = 0x0000000000001000;
  CS = 0x0000000000003FFE;
  DS = 0x0000000000003FFE;
  SS = 0x0000000000003FFE;
  XS = 0x0000000000003FFE;
  FLAGS = Mk_FLAGS_value(sail_zeros(16));
  STATUS = Mk_STATUS_value(0x0010);
  LPA = Mk_LPA_value(sail_zeros(64));
  PTCR = Mk_PTCR_value(sail_zeros(64));
  ASCR = Mk_ASCR_value(sail_zeros(64));
  foreach (i from 0 to 15) FLOAT[i] = sail_zeros(64);
  FSTATUS = Mk_FSTATUS_value(sail_zeros(16));
  FFLAGS = Mk_FFLAGS_value(sail_zeros(16));
  VSTATUS = Mk_VSTATUS_value(0x0001);
  foreach (i from 0 to 31) VECTOR[i] = sail_zeros(2048);
  foreach (i from 0 to 15) PREDICATE[i] = sail_zeros(256)
}

val place : (bits(64), list(bits(8))) -> unit
function place(address, bytes) = match bytes {
  [||] => (),
  b :: rest => {
    physical_write(address, 1, b);
    place(address + 1, rest)
  },
}

val byte_count : list(bits(8)) -> range(0, 14)
function byte_count(bytes) = match bytes {
  [||] => 0,
  _ :: rest => {
    let n = byte_count(rest);
    if n < 14 then n + 1 else 14
  },
}

val append_bytes : (list(bits(8)), list(bits(8))) -> list(bits(8))
function append_bytes(a, b) = match a {
  [||] => b,
  x :: rest => x :: append_bytes(rest, b),
}

// The bytes of an instruction, from its opcode-space bits after the framing and its payload bytes.
val extrashort : bits(7) -> list(bits(8))
function extrashort(op) = [|0b0 @ op|]

val short : bits(14) -> list(bits(8))
function short(op) = {
  let w = 0b10 @ op;
  [|w[15 .. 8], w[7 .. 0]|]
}

val medium : (bits(18), list(bits(8))) -> list(bits(8))
function medium(op, payload) = {
  let w = 0b11 @ get_slice_int(4, byte_count(payload), 0) @ op;
  append_bytes([|w[23 .. 16], w[15 .. 8], w[7 .. 0]|], payload)
}

val long : (bits(26), list(bits(8))) -> list(bits(8))
function long(op, payload) = {
  let w = 0b11 @ get_slice_int(4, byte_count(payload) + 1, 0) @ op;
  append_bytes([|w[31 .. 24], w[23 .. 16], w[15 .. 8], w[7 .. 0]|], payload)
}

val extralong : (bits(34), list(bits(8))) -> list(bits(8))
function extralong(op, payload) = {
  let w = 0b11 @ get_slice_int(4, byte_count(payload) + 2, 0) @ op;
  append_bytes([|w[39 .. 32], w[31 .. 24], w[23 .. 16], w[15 .. 8], w[7 .. 0]|], payload)
}

// Places the instruction at PC and executes it.
val run : list(bits(8)) -> step_result
function run(bytes) = {
  place(PC, bytes);
  step()
}

val committed : step_result -> bool
function committed(r) = match r {
  Step_committed() => true,
  Step_event(_) => false,
}

val raised : (step_result, exception_kind) -> bool
function raised(r, kind) = match r {
  Step_committed() => false,
  Step_event(e) => e.kind == kind,
}

val gpr : int -> bits(64)
function gpr(n) = {
  assert(0 <= n & n <= 15, "a general register");
  GENERAL[n]
}

val set_gpr : (int, bits(64)) -> unit
function set_gpr(n, v) = {
  assert(0 <= n & n <= 15, "a general register");
  GENERAL[n] = v
}
