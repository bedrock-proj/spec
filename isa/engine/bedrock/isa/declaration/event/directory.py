"""`event/`: the event classes, the frame, the shared error codes and the frame types."""

from typing import Annotated

from bedrock.declaration.child import Child
from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.isa.declaration.event.class_collection import ProcessorEventClassCollectionDeclaration
from bedrock.isa.declaration.event.error_code_collection import ProcessorEventErrorCodeCollectionDeclaration
from bedrock.isa.declaration.event.frame.main import ProcessorEventFrameDeclaration
from bedrock.isa.declaration.event.frame_type_collection import ProcessorEventFrameTypeCollectionDeclaration


class ProcessorEventDirectoryDeclaration(DirectoryDeclaration):
    """The events of the base module, with what their frames and error codes are made of."""

    FILE = None

    classes: Annotated[ProcessorEventClassCollectionDeclaration, Child(".")]
    frame: Annotated[ProcessorEventFrameDeclaration, Child(".")]
    error_codes: Annotated[ProcessorEventErrorCodeCollectionDeclaration, Child("error_codes")]
    frame_types: Annotated[ProcessorEventFrameTypeCollectionDeclaration, Child("frame_types")]
