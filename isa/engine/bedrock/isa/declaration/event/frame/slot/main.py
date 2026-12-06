"""A slot of the event frame."""

from typing import Annotated

from pydantic import Discriminator, Tag

from bedrock.declaration.key_discriminator import KeyDiscriminator
from bedrock.isa.declaration.event.frame.slot.layout import ProcessorEventFrameLayoutSlotDeclaration
from bedrock.isa.declaration.event.frame.slot.register import ProcessorEventFrameRegisterSlotDeclaration

type ProcessorEventFrameSlotDeclaration = Annotated[
    Annotated[ProcessorEventFrameRegisterSlotDeclaration, Tag("register")]
    | Annotated[ProcessorEventFrameLayoutSlotDeclaration, Tag("layout")],
    Discriminator(KeyDiscriminator({"register": ProcessorEventFrameRegisterSlotDeclaration}, default="layout")),
]
