val SRESTORE : operand(64) -> unit
function SRESTORE(record) = {
  let saved = read_BASE_SUPERVISOR(read(record));
  let status = saved.STATUS;
  if status[PM] == 0b0
     | (status[EA] == 0b0 & (status[EDEPTH] != 0x0 | status[UO] == 0b1 | saved.DFA == 0b1))
     | (status[UO] == 0b1 & UCTL[V] == 0b0)
  then raise_event(INVALID_CONTROL_VALUE);
  restore_BASE_SUPERVISOR(saved)
}
