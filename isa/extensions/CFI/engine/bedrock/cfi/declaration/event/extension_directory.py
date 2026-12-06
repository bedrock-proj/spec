"""`event/` of CFI: the event classes it adds events to, and the fields it gives the base frame."""

from typing import Annotated

from bedrock.cfi.declaration.event.frame_fragment import ProcessorEventFrameFragmentDeclaration
from bedrock.declaration.child import Child
from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.isa.declaration.event.extension_class_collection import ProcessorEventExtensionClassCollectionDeclaration


class ProcessorEventExtensionDirectoryDeclaration(DirectoryDeclaration):
    """The events CFI adds, by the base event class they belong to, and the slots of the base frame whose bits CFI
    names."""

    FILE = None

    classes: Annotated[ProcessorEventExtensionClassCollectionDeclaration, Child(".")]
    frame: Annotated[ProcessorEventFrameFragmentDeclaration, Child(".")]
