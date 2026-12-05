"""MemoryOrders: the C memory orders and the ISA orders they lower to."""

from bedrock.declaration.tree.node.declaration.file import FileDeclarationNode


class MemoryOrders(FileDeclarationNode):
    file_name = "memory_order.yaml"
