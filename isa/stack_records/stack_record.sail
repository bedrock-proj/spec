// The stack records. An instruction takes SS and SP once, before its first access to stack memory.

// Writes the near return record below SP and decrements SP by its size.
val write_near_return : bits(64) -> unit
function write_near_return(continuation) = {
  let top = wrap64(unsigned(read_sp()) - 8);
  let record = locate_memory(struct {
    ea = top, bytes = 8, segment = SEG_SS, access = Write_access, operand = implicit_operand, alignment = 0,
  });
  memory_write(record, 8, continuation);
  write_sp(top)
}
