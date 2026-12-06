"""A CPUID index number this specification fixes."""

from bedrock.isa.declaration.cpuid.index.field.number.main import CpuidIndexNumberBitLayoutFieldDeclaration


class CpuidIndexFixedNumberBitLayoutFieldDeclaration(CpuidIndexNumberBitLayoutFieldDeclaration):
    """A number every implementation reports as `value`."""

    value: int
