"""A slot of a stack record."""

from typing import Annotated

from pydantic import Discriminator, Tag

from bedrock.declaration.key_discriminator import KeyDiscriminator
from bedrock.isa.declaration.stack_record.slot.named import StackRecordNamedSlotDeclaration
from bedrock.isa.declaration.stack_record.slot.register import StackRecordRegisterSlotDeclaration

type StackRecordSlotDeclaration = Annotated[
    Annotated[StackRecordRegisterSlotDeclaration, Tag("register")]
    | Annotated[StackRecordNamedSlotDeclaration, Tag("named")],
    Discriminator(KeyDiscriminator({"register": StackRecordRegisterSlotDeclaration}, default="named")),
]
