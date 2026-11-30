val LJMP : (operand(64), operand(64)) -> unit
function LJMP(segment, target) = {
  let offset = read(target);
  let code = read(segment);
  require_valid_segment(code);
  CS.bits = code;
  set_next_pc(offset);
  indirect_transfer()
}
