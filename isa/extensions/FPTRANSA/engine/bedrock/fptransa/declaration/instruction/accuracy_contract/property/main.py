"""A property an accuracy contract guarantees for the approximate result."""

from typing import Annotated

from pydantic import Discriminator, Tag

from bedrock.declaration.key_discriminator import KeyDiscriminator
from bedrock.fptransa.declaration.instruction.accuracy_contract.property.monotonic import (
    AccuracyContractMonotonicPropertyDeclaration,
)
from bedrock.fptransa.declaration.instruction.accuracy_contract.property.range import (
    AccuracyContractRangePropertyDeclaration,
)
from bedrock.fptransa.declaration.instruction.accuracy_contract.property.symmetry import (
    AccuracyContractSymmetryPropertyDeclaration,
)

type AccuracyContractPropertyDeclaration = Annotated[
    Annotated[AccuracyContractSymmetryPropertyDeclaration, Tag("symmetry")]
    | Annotated[AccuracyContractMonotonicPropertyDeclaration, Tag("monotonic")]
    | Annotated[AccuracyContractRangePropertyDeclaration, Tag("range")],
    Discriminator(
        KeyDiscriminator(
            {
                "symmetry": AccuracyContractSymmetryPropertyDeclaration,
                "monotonic": AccuracyContractMonotonicPropertyDeclaration,
                "range": AccuracyContractRangePropertyDeclaration,
            }
        )
    ),
]
