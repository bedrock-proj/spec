"""A program property whose value is a set of bits, each named."""

from collections.abc import Sequence
from typing import Annotated, Literal

from pydantic import Discriminator, Tag

from bedrock.declaration.key_discriminator import KeyDiscriminator
from bedrock.declaration.latex_string import LatexString
from bedrock.declaration.main import Declaration
from bedrock.elf.declaration.properties.bits.extension import ProgramPropertyExtensionBitDeclaration
from bedrock.elf.declaration.properties.bits.feature import ProgramPropertyFeatureBitDeclaration


class ProgramPropertyBitsDeclaration(Declaration):
    """A property whose bits this property names. Linking merges the inputs' values by `merge`."""

    name: str
    type: int
    merge: Literal["and", "or"]
    description: LatexString
    bits: Sequence[
        Annotated[
            Annotated[ProgramPropertyFeatureBitDeclaration, Tag("feature")]
            | Annotated[ProgramPropertyExtensionBitDeclaration, Tag("extension")],
            Discriminator(KeyDiscriminator({"extension": ProgramPropertyExtensionBitDeclaration}, default="feature")),
        ]
    ]
