"""A field of a CPUID index layout: a predicate, or a number in one of its shapes."""

from typing import Annotated

from pydantic import Discriminator, Field, Tag

from bedrock.declaration.key_discriminator import KeyDiscriminator
from bedrock.isa.declaration.cpuid.index.field.number.fixed import CpuidIndexFixedNumberBitLayoutFieldDeclaration
from bedrock.isa.declaration.cpuid.index.field.number.main import CpuidIndexNumberBitLayoutFieldDeclaration
from bedrock.isa.declaration.cpuid.index.field.number.restricted import (
    CpuidIndexRestrictedNumberBitLayoutFieldDeclaration,
)
from bedrock.isa.declaration.cpuid.index.field.number.tbd import CpuidIndexTbdNumberBitLayoutFieldDeclaration
from bedrock.isa.declaration.cpuid.index.field.predicate import CpuidIndexPredicateBitLayoutFieldDeclaration

# `value`, `allowed` and `tbd` each narrow a number; a field writes at most one of them.
type _Number = Annotated[
    Annotated[CpuidIndexNumberBitLayoutFieldDeclaration, Tag("number")]
    | Annotated[CpuidIndexFixedNumberBitLayoutFieldDeclaration, Tag("value")]
    | Annotated[CpuidIndexRestrictedNumberBitLayoutFieldDeclaration, Tag("allowed")]
    | Annotated[CpuidIndexTbdNumberBitLayoutFieldDeclaration, Tag("tbd")],
    Discriminator(
        KeyDiscriminator(
            {
                "value": CpuidIndexFixedNumberBitLayoutFieldDeclaration,
                "allowed": CpuidIndexRestrictedNumberBitLayoutFieldDeclaration,
                "tbd": CpuidIndexTbdNumberBitLayoutFieldDeclaration,
            },
            default="number",
        )
    ),
]

type CpuidIndexBitLayoutFieldDeclaration = Annotated[
    CpuidIndexPredicateBitLayoutFieldDeclaration | _Number, Field(discriminator="kind")
]
