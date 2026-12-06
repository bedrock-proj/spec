"""`memory_order.yaml`: the memory orders an atomic operation takes."""

from bedrock.declaration.list_collection import ListCollection
from bedrock.declaration.main import Declaration
from bedrock.declaration.named_value import NamedValueDeclaration


class MemoryOrderDeclaration(Declaration):
    """The memory orders, each a value with its name."""

    orders: ListCollection[NamedValueDeclaration]
