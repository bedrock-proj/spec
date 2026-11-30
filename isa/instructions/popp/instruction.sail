val POPP : operand(128) -> unit
function POPP(dst) = {
  let record = read_PAIR();
  release_PAIR();
  write(dst, record.SECOND @ record.FIRST)
}
