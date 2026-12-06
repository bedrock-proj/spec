"""An event frame field that event delivery fills in."""

from typing import Literal

from bedrock.declaration.layout.field.described import DescribedBitLayoutFieldDeclaration


class ProcessorEventFrameDeliveryBitLayoutFieldDeclaration(DescribedBitLayoutFieldDeclaration):
    """A field delivery writes from the event itself: its code, the frame type, or the frame size."""

    kind: Literal["event_code", "frame_size", "frame_type"]
