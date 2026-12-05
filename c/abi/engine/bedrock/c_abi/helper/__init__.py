"""Helper: one runtime helper function."""

from bedrock.declaration.tree.node.collection import CollectionNode
from bedrock.declaration.tree.node.declaration import DeclarationNode


class Helper(DeclarationNode):
    file_name = "helper.yaml"


class Helpers(CollectionNode):
    directory_name = "helpers"
    list_file = "helper.yaml"
    element = Helper
    addressed = True
