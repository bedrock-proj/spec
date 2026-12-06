"""`class.yaml` in an extension's `event/`: the list of the event classes it adds events to."""

from bedrock.isa.declaration.event.class_collection import GenericProcessorEventClassCollectionDeclaration
from bedrock.isa.declaration.event.extension_class_directory import ProcessorEventExtensionClassDirectoryDeclaration


class ProcessorEventExtensionClassCollectionDeclaration(
    GenericProcessorEventClassCollectionDeclaration[ProcessorEventExtensionClassDirectoryDeclaration]
):
    """The base event classes an extension adds events to, each read at its directory."""
