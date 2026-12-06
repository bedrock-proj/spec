"""`frame.yaml` of CFI under `event/`: the fields CFI gives the slots of the base frame."""

from collections.abc import Sequence

from bedrock.declaration.layout.main import BitLayoutDeclaration
from bedrock.declaration.main import Declaration
from bedrock.isa.declaration.event.frame.field import ProcessorEventFrameBitLayoutFieldDeclaration


class ProcessorEventFrameFragmentSlotDeclaration(Declaration):
    """A slot of the base frame, by its name, and the layout CFI gives it."""

    name: str
    layout: BitLayoutDeclaration[ProcessorEventFrameBitLayoutFieldDeclaration]


class ProcessorEventFrameFragmentDeclaration(Declaration):
    """The slots of the base frame whose bits CFI names."""

    slots: Sequence[ProcessorEventFrameFragmentSlotDeclaration]
