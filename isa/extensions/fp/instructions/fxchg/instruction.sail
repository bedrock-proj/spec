val FXCHG : (operand(64), operand(64)) -> unit
function FXCHG(first, second) = {
  let left = read(first);
  let right = read(second);
  write(first, right);
  write(second, left)
}
