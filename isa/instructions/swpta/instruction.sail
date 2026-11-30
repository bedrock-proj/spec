val SWPTA : (operand(64), operand(16)) -> unit
function SWPTA(page_table, context) = {
  write_PTCR(read(page_table));
  write_ASCR([ASCR with ASID = read(context), AE = 0b1].bits)
}
