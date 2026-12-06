"""A slot of a state record."""

from typing import Annotated

from pydantic import Discriminator, Tag

from bedrock.declaration.key_discriminator import KeyDiscriminator
from bedrock.isa.declaration.state_record.slot.layout import StateRecordLayoutSlotDeclaration
from bedrock.isa.declaration.state_record.slot.registers import StateRecordRegistersSlotDeclaration

type StateRecordSlotDeclaration = Annotated[
    Annotated[StateRecordRegistersSlotDeclaration, Tag("registers")]
    | Annotated[StateRecordLayoutSlotDeclaration, Tag("layout")],
    Discriminator(KeyDiscriminator({"registers": StateRecordRegistersSlotDeclaration}, default="layout")),
]
