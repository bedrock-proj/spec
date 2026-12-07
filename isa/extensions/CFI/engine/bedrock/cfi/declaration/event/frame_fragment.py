"""`frame.yaml` of CFI under `event/`: the fields CFI gives the slots of the base frame."""

from collections.abc import Sequence

from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.declaration.layout.main import BitLayoutDeclaration
from bedrock.declaration.main import Declaration
from bedrock.declaration.reference import SpecificationReferenceDeclaration
from bedrock.isa.declaration.event.frame.field import ProcessorEventFrameBitLayoutFieldDeclaration


class ProcessorEventFrameFragmentSlotDeclaration(Declaration):
    """A slot of the base frame, which `augments` names, and the layout CFI gives it."""

    augments: SpecificationReferenceDeclaration
    layout: BitLayoutDeclaration[ProcessorEventFrameBitLayoutFieldDeclaration]


class ProcessorEventFrameFragmentDeclaration(DirectoryDeclaration):
    """The slots of the base frame whose bits CFI names."""

    FILE = "frame.yaml"

    slots: Sequence[ProcessorEventFrameFragmentSlotDeclaration]
