// The encoding number of a general-purpose register operand.
val counter_number : operand(64) -> bits(4)
function counter_number(counter) = {
  var number : bits(4) = sail_zeros(4);
  match counter {
    GENERAL(selected) => foreach (k from 0 to 15) if select_GENERAL_4(get_slice_int(4, k, 0)) == selected then
      number = get_slice_int(4, k, 0),
    _ => assert(false, "a counter is a general-purpose register"),
  };
  number
}

// The start of a repeat with a body of bytes bytes at the address after the REP or REPcc: the repeat state takes the
// body, the counter register, the condition and the address of the REP or REPcc, and PC moves to the body.
$[sail_helper "Repeat"]
val start_repeat : (instruction, int, CONDITION_CODE, operand(64)) -> unit
function start_repeat(body, bytes, condition, counter) = {
  REPEAT_CONTROL = [
    Mk_REPEAT_CONTROL_value(sail_zeros(64)) with
      ACTIVE = 0b1,
      COUNTER = counter_number(counter),
      CONDITION = CONDITION_CODE_bits_forwards(condition)
  ];
  REPEAT_PC = PC;
  repeat_body = Some(body);
  repeat_counter = Some(counter);
  repeat_body_bytes = bytes;
  set_next_pc(next_instruction_address())
}

val REPcc : (CONDITION_CODE, operand(64)) -> unit
function REPcc(cc, counter) = {
  let (body, bytes) = fetch_body(next_instruction_address());
  if not(repeat_allowed(body, cc == CONDITION_CODE_T)) then raise_event(RESERVED_INSTRUCTION_ENCODING);
  require_privilege(privilege_of(body));
  if read(counter) == sail_zeros(64) then set_next_pc(next_instruction_address() + get_slice_int(64, bytes, 0))
  else start_repeat(body, bytes, cc, counter)
}
