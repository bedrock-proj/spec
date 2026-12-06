"""`error_code.yaml` in `event/error_codes/`: the list of shared error codes."""

from bedrock.declaration.item_collection import GenericItemCollectionDeclaration
from bedrock.isa.declaration.event.error_code import ProcessorEventErrorCodeDeclaration


class ProcessorEventErrorCodeCollectionDeclaration(
    GenericItemCollectionDeclaration[ProcessorEventErrorCodeDeclaration]
):
    """The error codes that events refer to, each read at its directory."""

    FILE = "error_code.yaml"
