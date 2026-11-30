val FTEST : forall 'n, 'n in {32, 64}. (int('n), operand('n)) -> unit
function FTEST(size, src) = {
  let flags = flags_of_relation(fp_compare(read(src), zeros()));
  write_flags_FTEST(flags.Z, flags.N, flags.C, flags.V)
}
