"""`class.yaml` under `event/`: one event class."""

from bedrock.declaration.latex_string import LatexString
from bedrock.declaration.main import Declaration
from bedrock.declaration.reference import SpecificationReferenceDeclaration


class ProcessorEventClassDeclaration(Declaration):
    """An event class: its value and, when every event of the class delivers the same frame, that frame type."""

    value: int
    description: LatexString
    frame_type: SpecificationReferenceDeclaration | None = None
