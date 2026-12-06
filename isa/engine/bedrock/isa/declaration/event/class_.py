"""`class.yaml` under `event/`: one event class."""

from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.declaration.latex_string import LatexString
from bedrock.declaration.reference import SpecificationReferenceDeclaration


class ProcessorEventClassDeclaration(DirectoryDeclaration):
    """An event class: its value and, when every event of the class delivers the same frame, that frame type."""

    FILE = "class.yaml"

    value: int
    description: LatexString
    frame_type: SpecificationReferenceDeclaration | None = None
