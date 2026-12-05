"""CpuidLeaf: one CPUID leaf of a class."""

from bedrock.cpuid.index import LeafIndices
from bedrock.declaration.tree.node.collection import CollectionNode
from bedrock.declaration.tree.node.declaration import DeclarationNode
from bedrock.declaration.unparsed import Unparsed


class CpuidLeaf(DeclarationNode[Unparsed]):
    file_name = "leaf.yaml"
    contents = (LeafIndices,)


class CpuidLeaves(CollectionNode):
    directory_name = "leaves"
    list_file = "leaf.yaml"
    element = CpuidLeaf
    addressed = False
