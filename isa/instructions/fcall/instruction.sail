val FCALL : operand(64) -> unit
function FCALL(target) = {
  if LPA[A] == 0b1 then raise_event(INVALID_CONTROL_TRANSITION);
  let (destination, indirect) : (bits(64), bool) = match target {
    Relative(displacement) => (PC + displacement, false),
    _ => (read(target), true),
  };
  SP = SP - 0x0000000000000008;
  LPC = next_instruction_address();
  LPA = [Mk_LPA_value(sail_zeros(64)) with A = 0b1];
  set_next_pc(destination);
  if indirect then indirect_transfer()
}
