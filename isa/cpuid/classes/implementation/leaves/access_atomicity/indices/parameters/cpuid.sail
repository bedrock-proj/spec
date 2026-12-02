// ATOMICITY_GRANULE_BYTES, bits 15 through 0: a power of two from 8 through 4096.
val valid_CPUID_ACCESS_ATOMICITY_PARAMETERS : bits(64) -> bool
function valid_CPUID_ACCESS_ATOMICITY_PARAMETERS(value) = {
  let granule = unsigned(value[15 .. 0]);
  granule == 8 | granule == 16 | granule == 32 | granule == 64 | granule == 128 | granule == 256 | granule == 512
  | granule == 1024 | granule == 2048 | granule == 4096
}
