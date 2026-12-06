"""`memory_order.yaml`: the memory orders an atomic operation takes."""

from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.declaration.list_collection import ListCollection
from bedrock.declaration.named_value import NamedValueDeclaration


class MemoryOrderDeclaration(DirectoryDeclaration):
    """The memory orders, each a value with its name."""

    FILE = "memory_order.yaml"

    orders: ListCollection[NamedValueDeclaration]
