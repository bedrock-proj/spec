"""A field of an event frame slot layout."""

from typing import Annotated

from pydantic import Field

from bedrock.isa.declaration.event.frame.field.delivery import ProcessorEventFrameDeliveryBitLayoutFieldDeclaration
from bedrock.isa.declaration.state_value_field import StateValueBitLayoutFieldDeclaration

type ProcessorEventFrameBitLayoutFieldDeclaration = Annotated[
    StateValueBitLayoutFieldDeclaration | ProcessorEventFrameDeliveryBitLayoutFieldDeclaration,
    Field(discriminator="kind"),
]
