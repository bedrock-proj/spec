"""`extension.yaml` in `extensions/`: the list of extensions."""

from bedrock.declaration.item_collection import GenericItemCollectionDeclaration
from bedrock.isa.declaration.extension import ExtensionDeclaration


class ExtensionCollectionDeclaration(GenericItemCollectionDeclaration[ExtensionDeclaration]):
    """The extensions, each read from the `extension.yaml` in its directory."""

    FILE = "extension.yaml"
