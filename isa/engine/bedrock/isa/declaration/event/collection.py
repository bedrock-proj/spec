"""`event.yaml` in an event class directory: the list of its events."""

from bedrock.declaration.item_collection import GenericItemCollectionDeclaration
from bedrock.isa.declaration.event.main import ProcessorEventDeclaration


class ProcessorEventCollectionDeclaration(GenericItemCollectionDeclaration[ProcessorEventDeclaration]):
    """The events of an event class, each read at its directory."""

    FILE = "event.yaml"
