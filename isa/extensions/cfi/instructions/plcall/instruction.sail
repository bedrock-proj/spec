val PLCALL : (operand(64), operand(64)) -> unit
function PLCALL(segment, target) = {
  require_cfi_key();
  if LPA[A] == 0b1 then raise_event(INVALID_CONTROL_TRANSITION);
  let offset = read(target);
  let code = read(segment);
  require_valid_segment(code);
  let continuation = next_instruction_address();
  let pa = pointer_authentication(PA_LONG, continuation, CS.bits, SP - 0x0000000000000018);
  write_PROTECTED_LONG_RETURN(struct { PC = continuation, CS = CS.bits, PA = zero_extend(pa) });
  CS.bits = code;
  set_next_pc(offset);
  indirect_transfer()
}
