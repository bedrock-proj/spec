val TARM : (operand(64), operand(64)) -> unit
function TARM(deadline, identity) = {
  let posted = read(identity);
  if as_unsigned(posted) < 1 | as_unsigned(posted) > as_unsigned(ICAP[MAX_ID])
  then raise_event(INVALID_CONTROL_VALUE);
  let target = read(deadline);
  if as_signed(target - TIMEBASE) > 0 then {
    DEADLINE = target;
    DEADLINE_CONTROL = [DEADLINE_CONTROL with ARMED = 0b1, IDENTITY = posted[23 .. 0]]
  } else {
    DEADLINE_CONTROL[ARMED] = 0b0;
    post_interrupt(posted[23 .. 0])
  }
}
