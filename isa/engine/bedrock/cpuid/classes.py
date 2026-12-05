"""CpuidClass: one CPUID class and its leaves."""

from bedrock.cpuid.leaf import CpuidLeaves
from bedrock.declaration.tree.node.collection import CollectionNode
from bedrock.declaration.tree.node.declaration import DeclarationNode
from bedrock.declaration.unparsed import Unparsed


class CpuidClass(DeclarationNode[Unparsed]):
    file_name = "class.yaml"
    contents = (CpuidLeaves,)


class CpuidClasses(CollectionNode):
    directory_name = "classes"
    list_file = "class.yaml"
    element = CpuidClass
    addressed = True
