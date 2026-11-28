val CALL : operand(64) -> unit
function CALL(target) = {
  if LPA[A] == 0b1 then raise_event(INVALID_CONTROL_TRANSITION);
  let (destination, indirect) : (bits(64), bool) = match target {
    Relative(displacement) => (PC + displacement, false),
    _ => (read(target), true),
  };
  write_NEAR_RETURN(struct { PC = next_instruction_address() });
  set_next_pc(destination);
  if indirect then indirect_transfer()
}
