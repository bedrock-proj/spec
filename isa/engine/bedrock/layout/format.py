"""Format: a bit layout that several declarations share."""

from bedrock.declaration.tree.node.collection import CollectionNode
from bedrock.declaration.tree.node.declaration import DeclarationNode


class Format(DeclarationNode):
    file_name = "format.yaml"


class Formats(CollectionNode):
    directory_name = "formats"
    list_file = "format.yaml"
    element = Format
    addressed = True
