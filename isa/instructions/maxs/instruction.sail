val MAXS : forall 'n, 'n in {8, 16, 32, 64}. (int('n), operand('n), operand('n)) -> unit
function MAXS(size, src, dst) = {
  let source = read(src);
  let destination = read_for_update(dst);
  let maximum = if as_signed(source) > as_signed(destination) then source else destination;
  write_sign_extended(dst, maximum)
}
