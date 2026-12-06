"""`event.yaml`: one event of an event class."""

from typing import Literal

from bedrock.declaration.latex_string import LatexString
from bedrock.declaration.main import Declaration
from bedrock.declaration.reference import SpecificationReferenceDeclaration


class ProcessorEventDeclaration(Declaration):
    """An event: its selector, the frame it delivers, and the program counter the frame saves."""

    description: LatexString
    selector: int
    frame_type: SpecificationReferenceDeclaration
    saved_pc: Literal["current", "failed", "next"]
    error_code: SpecificationReferenceDeclaration | None = None
