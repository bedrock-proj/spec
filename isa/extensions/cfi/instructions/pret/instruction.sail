val PRET : unit -> unit
function PRET() = {
  require_cfi_key();
  if LPA[A] == 0b1 then {
    if LPA[PA] != pointer_authentication(PA_NEAR, LPC, zeros(), SP) then
      raise_event(RETURN_AUTHENTICATION_FAILURE);
    SP = SP + 0x0000000000000010;
    set_next_pc(LPC);
    LPC = zeros();
    LPA[A] = 0b0;
    LPA[PA] = zeros()
  } else {
    let record = read_PROTECTED_NEAR_RETURN();
    if record.PA != zero_extend(pointer_authentication(PA_NEAR, record.PC, zeros(), SP)) then
      raise_event(RETURN_AUTHENTICATION_FAILURE);
    release_PROTECTED_NEAR_RETURN();
    set_next_pc(record.PC)
  }
}
