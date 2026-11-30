val RDSEG : (operand(64), operand(64)) -> unit
function RDSEG(src, dst) = {
  write(dst, read(src))
}
