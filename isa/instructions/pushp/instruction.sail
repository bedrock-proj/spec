val PUSHP : operand(128) -> unit
function PUSHP(src) = {
  let pair = read(src);
  write_PAIR(struct { SECOND = pair[127 .. 64], FIRST = pair[63 .. 0] })
}
