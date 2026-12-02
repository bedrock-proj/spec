// VENDOR_ID, bits 63 through 48: its bits 6 through 0 hold the final byte of a JEP106 code without its parity bit,
// and a final byte is not 0x7F.
val valid_CPUID_BASE_IDENTITY_IDENTITY : bits(64) -> bool
function valid_CPUID_BASE_IDENTITY_IDENTITY(value) = value[54 .. 48] != 0b1111111
