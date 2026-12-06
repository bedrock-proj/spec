"""`class.yaml` under `event/`: one event class."""

from typing import Annotated

from bedrock.declaration.child import Child
from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.declaration.latex_string import LatexString
from bedrock.declaration.reference import SpecificationReferenceDeclaration
from bedrock.isa.declaration.event.collection import ProcessorEventCollectionDeclaration


class ProcessorEventClassDeclaration(DirectoryDeclaration):
    """An event class: its value, when every event of the class delivers the same frame, that frame type, and its
    events, listed beside it when it has any."""

    FILE = "class.yaml"

    value: int
    description: LatexString
    frame_type: SpecificationReferenceDeclaration | None = None
    events: Annotated[ProcessorEventCollectionDeclaration | None, Child(".", optional=True)]
