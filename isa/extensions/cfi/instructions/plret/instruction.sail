val PLRET : unit -> unit
function PLRET() = {
  require_cfi_key();
  if LPA[A] == 0b1 then raise_event(INVALID_CONTROL_TRANSITION);
  let record = read_PROTECTED_LONG_RETURN();
  if record.PA != zero_extend(pointer_authentication(PA_LONG, record.PC, record.CS, SP)) then
    raise_event(RETURN_AUTHENTICATION_FAILURE);
  require_valid_segment(record.CS);
  release_PROTECTED_LONG_RETURN();
  CS.bits = record.CS;
  set_next_pc(record.PC)
}
