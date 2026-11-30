val FCMP : forall 'n, 'n in {32, 64}. (int('n), operand('n), operand('n)) -> unit
function FCMP(size, rhs, lhs) = {
  let flags = flags_of_relation(fp_compare(read(lhs), read(rhs)));
  write_flags_FCMP(flags.Z, flags.N, flags.C, flags.V)
}
