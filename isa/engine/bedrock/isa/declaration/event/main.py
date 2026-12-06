"""`event.yaml`: one event of an event class."""

from typing import Literal

from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.declaration.latex_string import LatexString
from bedrock.declaration.reference import SpecificationReferenceDeclaration


class ProcessorEventDeclaration(DirectoryDeclaration):
    """An event: its selector, the frame it delivers, and the program counter the frame saves."""

    FILE = "event.yaml"

    description: LatexString
    selector: int
    frame_type: SpecificationReferenceDeclaration
    saved_pc: Literal["current", "failed", "next"]
    error_code: SpecificationReferenceDeclaration | None = None
