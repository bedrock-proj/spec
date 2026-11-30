val FCLR : operand(64) -> unit
function FCLR(dst) = {
  write(dst, zeros())
}
