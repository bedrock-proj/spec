"""MemoryOrders: the C memory orders and the ISA orders they lower to."""

from bedrock.declaration.tree.node.declaration.file import FileDeclarationNode
from bedrock.declaration.unparsed import Unparsed


class MemoryOrders(FileDeclarationNode[Unparsed]):
    file_name = "memory_order.yaml"
