val PUSH : operand(64) -> unit
function PUSH(src) = {
  write_VALUE(struct { VALUE = read(src) })
}
