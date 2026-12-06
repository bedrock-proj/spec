"""Where a relocation may apply: in data, on another relocation, or on an instruction's operand."""

from typing import Annotated, Literal

from pydantic import Discriminator, Tag

from bedrock.declaration.key_discriminator import KeyDiscriminator
from bedrock.elf.declaration.relocation.place.form import RelocationFormPlaceDeclaration
from bedrock.elf.declaration.relocation.place.instruction import RelocationInstructionPlaceDeclaration
from bedrock.elf.declaration.relocation.place.operand import RelocationOperandPlaceDeclaration

# A place that is not a mapping is a word.
type RelocationPlaceDeclaration = Annotated[
    Annotated[Literal["data", "relocation"], Tag("word")]
    | Annotated[RelocationFormPlaceDeclaration, Tag("form")]
    | Annotated[RelocationInstructionPlaceDeclaration, Tag("instruction")]
    | Annotated[RelocationOperandPlaceDeclaration, Tag("operand")],
    Discriminator(
        KeyDiscriminator(
            {
                "form": RelocationFormPlaceDeclaration,
                "instruction": RelocationInstructionPlaceDeclaration,
                "operand": RelocationOperandPlaceDeclaration,
            },
            default="word",
        )
    ),
]
