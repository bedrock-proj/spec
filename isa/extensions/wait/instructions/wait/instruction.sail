val WAIT : forall 'n, 'n in {8, 16, 32, 64}. (int('n), operand('n), address) -> unit
function WAIT(size, expected, memory) = {
  let (value, monitor) : (bits('n), bits(64)) = monitored_read(memory);
  if value == read(expected) then arm_monitor(monitor)
}
