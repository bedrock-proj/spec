"""A CPUID index number whose meaning this specification has not settled."""

from typing import Literal

from bedrock.isa.declaration.cpuid.index.field.number.main import CpuidIndexNumberBitLayoutFieldDeclaration


class CpuidIndexTbdNumberBitLayoutFieldDeclaration(CpuidIndexNumberBitLayoutFieldDeclaration):
    """A number whose encoding is still to be decided (`tbd: true`)."""

    tbd: Literal[True]
