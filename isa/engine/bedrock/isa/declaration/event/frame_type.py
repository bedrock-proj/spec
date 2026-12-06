"""`frame_type.yaml`: which payload slots an event frame carries."""

from collections.abc import Sequence

from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.declaration.latex_string import LatexString
from bedrock.declaration.reference import SpecificationReferenceDeclaration


class ProcessorEventFrameTypeDeclaration(DirectoryDeclaration):
    """A frame type: its code and, in order, the frame payload slots it fills."""

    FILE = "frame_type.yaml"

    code: int
    description: LatexString
    payload_slots: Sequence[SpecificationReferenceDeclaration] = ()
