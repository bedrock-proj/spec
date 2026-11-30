val WRSEG : (operand(64), operand(64)) -> unit
function WRSEG(src, dst) = {
  let value = read(src);
  require_valid_segment(value);
  write(dst, value)
}
