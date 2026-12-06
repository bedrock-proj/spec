"""`frame.yaml` under `event/`: the frame event delivery writes."""

from collections.abc import Sequence

from bedrock.declaration.main import Declaration
from bedrock.isa.declaration.event.frame.payload_slot import ProcessorEventFramePayloadSlotDeclaration
from bedrock.isa.declaration.event.frame.slot.main import ProcessorEventFrameSlotDeclaration


class ProcessorEventFrameDeclaration(Declaration):
    """The event frame: its alignment in bytes, the slots every frame has, and the payload slots frame types choose."""

    align: int
    slots: Sequence[ProcessorEventFrameSlotDeclaration]
    payload_slots: Sequence[ProcessorEventFramePayloadSlotDeclaration]
