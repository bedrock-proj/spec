val PCALL : operand(64) -> unit
function PCALL(target) = {
  require_cfi_key();
  if LPA[A] == 0b1 then raise_event(INVALID_CONTROL_TRANSITION);
  let (destination, indirect) : (bits(64), bool) = match target {
    Relative(displacement) => (PC + displacement, false),
    _ => (read(target), true),
  };
  let continuation = next_instruction_address();
  let pa = pointer_authentication(PA_NEAR, continuation, zeros(), SP - 0x0000000000000010);
  write_PROTECTED_NEAR_RETURN(struct {PC = continuation, PA = zero_extend(pa)});
  set_next_pc(destination);
  if indirect then indirect_transfer()
}
