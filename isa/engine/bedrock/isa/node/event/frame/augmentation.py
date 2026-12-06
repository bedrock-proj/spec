"""The bits an extension names in a slot of the base event frame."""

from dataclasses import dataclass

from bedrock.declaration.layout.main import BitLayoutDeclaration
from bedrock.declaration.reference import SpecificationReferenceDeclaration
from bedrock.isa.declaration.event.frame.field import ProcessorEventFrameBitLayoutFieldDeclaration
from bedrock.node.file import NodeFile


@dataclass(frozen=True, slots=True)
class ProcessorEventFrameAugmentation:
    """The fields of `layout` that the file `file` adds to the slot `name` of the base frame, which `augments` names as
    a member of the frame (CFI's fragment, ADR 0034)."""

    augments: SpecificationReferenceDeclaration
    name: str
    layout: BitLayoutDeclaration[ProcessorEventFrameBitLayoutFieldDeclaration]
    file: NodeFile
