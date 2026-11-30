val FPCALL : operand(64) -> unit
function FPCALL(target) = {
  require_cfi_key();
  if LPA[A] == 0b1 then raise_event(INVALID_CONTROL_TRANSITION);
  let (destination, indirect) : (bits(64), bool) = match target {
    Relative(displacement) => (PC + displacement, false),
    _ => (read(target), true),
  };
  SP = SP - 0x0000000000000010;
  LPC = next_instruction_address();
  LPA[A] = 0b1;
  LPA[PA] = pointer_authentication(PA_NEAR, LPC, zeros(), SP);
  set_next_pc(destination);
  if indirect then indirect_transfer()
}
