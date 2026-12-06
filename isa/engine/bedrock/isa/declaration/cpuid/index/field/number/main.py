"""A CPUID index field that holds a number."""

from typing import Literal

from bedrock.declaration.layout.field.described import DescribedBitLayoutFieldDeclaration


class CpuidIndexNumberBitLayoutFieldDeclaration(DescribedBitLayoutFieldDeclaration):
    """A number the implementation reports. Its values may be named; the subclasses narrow what it may be."""

    kind: Literal["number"]
