val IJcc : (CONDITION_CODE, operand(64), operand(64), operand(64)) -> unit
function IJcc(cc, index, bound, target) = {
  let incremented = read(index) + 0x0000000000000001;
  if incremented != read(bound) & condition_holds(cc) then {
    set_next_pc(read(target));
    indirect_transfer()
  };
  write(index, incremented)
}
