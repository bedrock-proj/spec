val LDP : (address, operand(128)) -> unit
function LDP(memory, dst) = {
  write(dst, read_aligned_memory(memory))
}
