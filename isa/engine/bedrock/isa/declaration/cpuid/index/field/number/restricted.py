"""A CPUID index number this specification restricts to a set."""

from bedrock.declaration.set import ScalarSetDeclaration
from bedrock.isa.declaration.cpuid.index.field.number.main import CpuidIndexNumberBitLayoutFieldDeclaration


class CpuidIndexRestrictedNumberBitLayoutFieldDeclaration(CpuidIndexNumberBitLayoutFieldDeclaration):
    """A number an implementation reports from the `allowed` set."""

    allowed: ScalarSetDeclaration[int]
