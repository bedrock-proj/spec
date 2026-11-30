val PMOV_LOAD : (address, operand(PREDICATE_width)) -> unit
function PMOV_LOAD(src, dst) = {
  write(dst, read_predicate_memory(src))
}

val PMOV_STORE : (operand(PREDICATE_width), address) -> unit
function PMOV_STORE(src, dst) = {
  write_predicate_memory(dst, read(src))
}
