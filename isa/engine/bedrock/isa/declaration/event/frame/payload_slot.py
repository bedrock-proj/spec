"""A payload slot of the event frame: a slot a frame type may fill."""

from bedrock.declaration.latex_string import LatexString
from bedrock.declaration.main import Declaration


class ProcessorEventFramePayloadSlotDeclaration(Declaration):
    """A payload slot. A frame type lists the payload slots it fills (`payload_slots`)."""

    name: str
    description: LatexString
