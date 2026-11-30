val LRET : unit -> unit
function LRET() = {
  if LPA[A] == 0b1 then raise_event(INVALID_CONTROL_TRANSITION);
  let record = read_LONG_RETURN();
  require_valid_segment(record.CS);
  release_LONG_RETURN();
  CS.bits = record.CS;
  set_next_pc(record.PC)
}
