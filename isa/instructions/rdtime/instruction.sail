val RDTIME : operand(64) -> unit
function RDTIME(dst) = {
  write(dst, TIMEBASE)
}
