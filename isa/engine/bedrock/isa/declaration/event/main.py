"""`event.yaml`: one event of an event class."""

from typing import Annotated, Literal

from bedrock.declaration.child import Child
from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.declaration.latex_string import LatexString
from bedrock.declaration.reference import SpecificationReferenceDeclaration
from bedrock.isa.declaration.event.error_code import ProcessorEventErrorCodeDeclaration


class ProcessorEventDeclaration(DirectoryDeclaration):
    """An event: its selector, the frame it delivers, and the program counter the frame saves.

    `error_code` refers to a shared error code; `own_error_code` is the error code written beside the event.
    """

    FILE = "event.yaml"

    description: LatexString
    selector: int
    frame_type: SpecificationReferenceDeclaration
    saved_pc: Literal["current", "failed", "next"]
    error_code: SpecificationReferenceDeclaration | None = None
    own_error_code: Annotated[ProcessorEventErrorCodeDeclaration | None, Child(".", optional=True)]
