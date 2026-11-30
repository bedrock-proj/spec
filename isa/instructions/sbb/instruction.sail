val SBB : forall 'n, 'n in {8, 16, 32, 64}. (int('n), operand('n), operand('n)) -> unit
function SBB(size, src, dst) = {
  let difference = integer_subtract(read_for_update(dst), read(src), FLAGS[C]);
  write(dst, difference.value);
  write_flags_SBB(difference.Z, difference.N, difference.C, difference.V)
}
