val STP : (operand(128), address) -> unit
function STP(src, memory) = {
  write_aligned_memory(memory, read(src))
}
