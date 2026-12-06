"""`event/` of an extension that adds only events: the event classes it adds them to."""

from typing import Annotated

from bedrock.declaration.child import Child
from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.isa.declaration.event.extension_class_collection import ProcessorEventExtensionClassCollectionDeclaration


class ProcessorEventExtensionDirectoryDeclaration(DirectoryDeclaration):
    """The events an extension adds, by the base event class they belong to (FP, VECTOR)."""

    FILE = None

    classes: Annotated[ProcessorEventExtensionClassCollectionDeclaration, Child(".")]
