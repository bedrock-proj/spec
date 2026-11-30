val REVBIT : forall 'n, 'n in {8, 16, 32, 64}. (int('n), operand('n)) -> unit
function REVBIT(size, dst) = {
  let value = read(dst);
  var reversed : bits('n) = zeros();
  foreach (i from 0 to size - 1) reversed[size - 1 - i] = value[i];
  write(dst, reversed)
}
