"""`class.yaml` in `event/`: the list of event classes."""

from typing import Generic, TypeVar

from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.declaration.item_collection import GenericItemCollectionDeclaration
from bedrock.isa.declaration.event.class_ import ProcessorEventClassDeclaration

ClassT = TypeVar("ClassT", bound=DirectoryDeclaration, covariant=True)


# A module closes this frame with its item type: an extension's items are the base classes it adds events to.
class GenericProcessorEventClassCollectionDeclaration(
    GenericItemCollectionDeclaration[ClassT],
    Generic[ClassT],  # noqa: UP046
):
    """The event classes of a module, each read at its directory."""

    FILE = "class.yaml"


class ProcessorEventClassCollectionDeclaration(
    GenericProcessorEventClassCollectionDeclaration[ProcessorEventClassDeclaration]
):
    """The event classes of the base module."""
