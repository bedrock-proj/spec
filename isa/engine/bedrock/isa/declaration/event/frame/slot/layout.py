"""An event frame slot written as a layout."""

from bedrock.declaration.latex_string import LatexString
from bedrock.declaration.layout.main import GenericBitLayoutDeclaration
from bedrock.declaration.main import Declaration
from bedrock.isa.declaration.event.frame.field.main import ProcessorEventFrameBitLayoutFieldDeclaration


class ProcessorEventFrameLayoutSlotDeclaration(Declaration):
    """A named slot whose fields hold saved state or what delivery writes."""

    name: str
    description: LatexString
    layout: GenericBitLayoutDeclaration[ProcessorEventFrameBitLayoutFieldDeclaration]
