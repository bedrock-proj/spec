val CPUID : operand(64) -> unit
function CPUID(query) = {
  write(query, cpuid_result(read(query)))
}
