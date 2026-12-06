"""`frame_type.yaml`: which payload slots an event frame carries."""

from collections.abc import Sequence

from bedrock.declaration.latex_string import LatexString
from bedrock.declaration.main import Declaration
from bedrock.declaration.reference import SpecificationReferenceDeclaration


class ProcessorEventFrameTypeDeclaration(Declaration):
    """A frame type: its code and, in order, the frame payload slots it fills."""

    code: int
    description: LatexString
    payload_slots: Sequence[SpecificationReferenceDeclaration] = ()
