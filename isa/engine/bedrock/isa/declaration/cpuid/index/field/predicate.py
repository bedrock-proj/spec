"""A CPUID index field that says whether something is there."""

from typing import Literal

from bedrock.declaration.layout.field.described import DescribedBitLayoutFieldDeclaration


class CpuidIndexPredicateBitLayoutFieldDeclaration(DescribedBitLayoutFieldDeclaration):
    """A one-bit answer: the feature or resource the description names is present."""

    kind: Literal["predicate"]
