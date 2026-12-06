"""`frame_type.yaml` in `event/frame_types/`: the list of frame types."""

from bedrock.declaration.item_collection import GenericItemCollectionDeclaration
from bedrock.isa.declaration.event.frame_type import ProcessorEventFrameTypeDeclaration


class ProcessorEventFrameTypeCollectionDeclaration(
    GenericItemCollectionDeclaration[ProcessorEventFrameTypeDeclaration]
):
    """The event frame types, each read at its directory."""

    FILE = "frame_type.yaml"
