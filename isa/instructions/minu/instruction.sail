val MINU : forall 'n, 'n in {8, 16, 32, 64}. (int('n), operand('n), operand('n)) -> unit
function MINU(size, src, dst) = {
  let source = read(src);
  let destination = read(dst);
  write(dst, if as_unsigned(source) < as_unsigned(destination) then source else destination)
}
