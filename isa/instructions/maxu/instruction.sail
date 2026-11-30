val MAXU : forall 'n, 'n in {8, 16, 32, 64}. (int('n), operand('n), operand('n)) -> unit
function MAXU(size, src, dst) = {
  let source = read(src);
  let destination = read_for_update(dst);
  let maximum = if as_unsigned(source) > as_unsigned(destination) then source else destination;
  write(dst, maximum)
}
