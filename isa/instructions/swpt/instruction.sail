val SWPT : operand(64) -> unit
function SWPT(src) = {
  write_PTCR(read(src));
  write_ASCR(zeros());
  invalidate_untagged()
}
