"""CpuidIndex: one CPUID index and its result fields."""

from bedrock.declaration.tree.node.collection import CollectionNode
from bedrock.declaration.tree.node.declaration import DeclarationNode
from bedrock.declaration.unparsed import Unparsed


class CpuidIndex(DeclarationNode[Unparsed]):
    file_name = "index.yaml"


class LeafIndices(CollectionNode):
    """The indices of a CPUID leaf."""

    directory_name = "indices"
    list_file = "index.yaml"
    element = CpuidIndex
    addressed = False


class CpuidIndices(CollectionNode):
    """The indices that an extension adds to the CPUID space of its own."""

    directory_name = "indices"
    list_file = "index.yaml"
    element = CpuidIndex
    addressed = True
