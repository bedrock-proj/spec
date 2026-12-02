val valid_CPUID_BASE_IDENTITY_PROCESSOR_NAME : list(bits(64)) -> bool
function valid_CPUID_BASE_IDENTITY_PROCESSOR_NAME(results) = valid_cpuid_name(results)
