val LEA : forall 'n, 'n in {8, 16, 32, 64}. (int('n), operand('n), operand('n)) -> unit
function LEA(size, src, dst) = {
  match src {
    Memory(location) => write(dst, integer_bits(as_unsigned(location.offset))),
    _ => write(dst, read(src)),
  }
}
