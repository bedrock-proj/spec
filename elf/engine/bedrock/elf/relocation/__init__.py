"""Relocation: one relocation type."""

from bedrock.declaration.tree.node.collection import CollectionNode
from bedrock.declaration.tree.node.declaration import DeclarationNode


class Relocation(DeclarationNode):
    file_name = "relocation.yaml"


class Relocations(CollectionNode):
    directory_name = "relocations"
    list_file = "relocation.yaml"
    element = Relocation
    addressed = True
