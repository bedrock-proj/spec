"""An event class directory of an extension: the events it adds to a base event class."""

from typing import Annotated

from bedrock.declaration.child import Child
from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.isa.declaration.event.collection import ProcessorEventCollectionDeclaration


class ProcessorEventExtensionClassDirectoryDeclaration(DirectoryDeclaration):
    """The events an extension adds to a base event class, listed in the class's directory."""

    FILE = None

    events: Annotated[ProcessorEventCollectionDeclaration, Child(".")]
