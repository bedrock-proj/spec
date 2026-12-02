// TICKS_PER_SECOND: an exact nonzero integer.
val valid_CPUID_TIMEBASE_PARAMETERS : bits(64) -> bool
function valid_CPUID_TIMEBASE_PARAMETERS(value) = value != sail_zeros(64)
