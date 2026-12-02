// LA45 (bit 2) and LA56 (bit 3): every implementation reports at least one of them.
val valid_CPUID_ADDRESS_WIDTHS_TRANSLATION_FORMATS : bits(64) -> bool
function valid_CPUID_ADDRESS_WIDTHS_TRANSLATION_FORMATS(value) = value[3 .. 2] != 0b00
