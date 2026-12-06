"""A field of an event frame slot layout."""

from typing import Literal

from bedrock.declaration.layout.field.main import GenericBitLayoutFieldDeclaration


class ProcessorEventFrameBitLayoutFieldDeclaration(
    GenericBitLayoutFieldDeclaration[Literal["event_code", "frame_size", "frame_type", "value"]]
):
    """A field delivery writes from the event itself (its code, the frame type, the frame size), or one that saves the
    `value` of the state `state` names."""
