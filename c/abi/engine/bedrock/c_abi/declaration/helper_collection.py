"""`helper.yaml` in `helpers/`: the list of runtime helpers."""

from bedrock.c_abi.declaration.helper import RuntimeHelperDeclaration
from bedrock.declaration.item_collection import GenericItemCollectionDeclaration


class HelperCollectionDeclaration(GenericItemCollectionDeclaration[RuntimeHelperDeclaration]):
    """The runtime helpers, each read at its directory."""

    FILE = "helper.yaml"
