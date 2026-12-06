"""`properties.yaml`: the processor-specific GNU program properties."""

from collections.abc import Sequence
from typing import Annotated

from pydantic import Discriminator, Tag

from bedrock.declaration.key_discriminator import KeyDiscriminator
from bedrock.declaration.main import Declaration
from bedrock.declaration.reference import SpecificationReferenceDeclaration
from bedrock.elf.declaration.properties.bits.main import ProgramPropertyBitsDeclaration
from bedrock.elf.declaration.properties.bits_of import ProgramPropertyBitsOfDeclaration
from bedrock.elf.declaration.properties.values import ProgramPropertyValuesDeclaration

type ProgramPropertyDeclaration = Annotated[
    Annotated[ProgramPropertyBitsDeclaration, Tag("bits")]
    | Annotated[ProgramPropertyBitsOfDeclaration, Tag("bits_of")]
    | Annotated[ProgramPropertyValuesDeclaration, Tag("values")],
    Discriminator(
        KeyDiscriminator(
            {
                "bits": ProgramPropertyBitsDeclaration,
                "bits_of": ProgramPropertyBitsOfDeclaration,
                "values": ProgramPropertyValuesDeclaration,
            }
        )
    ),
]


class ProgramPropertiesDeclaration(Declaration):
    """The size of a property's data and the properties."""

    data: SpecificationReferenceDeclaration
    properties: Sequence[ProgramPropertyDeclaration]
