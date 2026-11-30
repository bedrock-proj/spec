val DJcc : (CONDITION_CODE, operand(64), operand(64)) -> unit
function DJcc(cc, counter, target) = {
  let remaining = read(counter) - 0x0000000000000001;
  if remaining != zeros() & condition_holds(cc) then {
    set_next_pc(read(target));
    indirect_transfer()
  };
  write(counter, remaining)
}
