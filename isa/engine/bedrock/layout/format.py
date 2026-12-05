"""Format: a bit layout that several declarations share."""

from bedrock.declaration.tree.node.collection import CollectionNode
from bedrock.declaration.tree.node.declaration import DeclarationNode
from bedrock.declaration.unparsed import Unparsed


class Format(DeclarationNode[Unparsed]):
    file_name = "format.yaml"


class Formats(CollectionNode):
    directory_name = "formats"
    list_file = "format.yaml"
    element = Format
    addressed = True
