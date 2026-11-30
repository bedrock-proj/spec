val RDPMC : (bits(64), operand(64)) -> unit
function RDPMC(counter_id, dst) = {
  write(dst, read_PERFORMANCE_COUNTERS(counter_id))
}
