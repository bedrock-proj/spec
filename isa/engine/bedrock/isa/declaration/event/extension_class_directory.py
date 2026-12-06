"""An event class directory of an extension: the base event class it adds to, and the events it adds."""

from typing import Annotated

from bedrock.declaration.child import Child
from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.isa.declaration.event.class_augments import ProcessorEventClassAugmentsDeclaration
from bedrock.isa.declaration.event.collection import ProcessorEventCollectionDeclaration


class ProcessorEventExtensionClassDirectoryDeclaration(DirectoryDeclaration):
    """The events an extension adds to a base event class: `class_` names the class, and the events are listed beside
    it."""

    FILE = None

    class_: Annotated[ProcessorEventClassAugmentsDeclaration, Child(".")]
    events: Annotated[ProcessorEventCollectionDeclaration, Child(".")]
