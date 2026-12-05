"""Helper: one runtime helper function."""

from bedrock.declaration.tree.node.collection import CollectionNode
from bedrock.declaration.tree.node.declaration import DeclarationNode
from bedrock.declaration.unparsed import Unparsed


class Helper(DeclarationNode[Unparsed]):
    file_name = "helper.yaml"


class Helpers(CollectionNode):
    directory_name = "helpers"
    list_file = "helper.yaml"
    element = Helper
    addressed = True
