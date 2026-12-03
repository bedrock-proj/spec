val UWAIT : forall 'n, 'n in {8, 16, 32, 64}. (int('n), operand('n), address) -> unit
function UWAIT(size, expected, memory) = {
  let (value, monitor) : (bits('n), bits(64)) = user_monitored_read(memory, MEMORY_ORDER_ACQUIRE);
  if value == read(expected) then arm_monitor(monitor)
}
