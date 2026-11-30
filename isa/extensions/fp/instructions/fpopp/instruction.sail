val FPOPP : operand(128) -> unit
function FPOPP(dst) = {
  let record = read_PAIR();
  release_PAIR();
  write(dst, record.SECOND @ record.FIRST)
}
