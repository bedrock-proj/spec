val LCALL : (operand(64), operand(64)) -> unit
function LCALL(segment, target) = {
  if LPA[A] == 0b1 then raise_event(INVALID_CONTROL_TRANSITION);
  let offset = read(target);
  let code = read(segment);
  require_valid_segment(code);
  write_LONG_RETURN(struct { PC = next_instruction_address(), CS = CS.bits });
  CS.bits = code;
  set_next_pc(offset);
  indirect_transfer()
}
