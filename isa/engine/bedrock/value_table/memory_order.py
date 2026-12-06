"""MemoryOrders: the memory orders and their encodings."""

from pydantic import BaseModel

from bedrock.declaration.content import CONTENT_CONFIG, Items
from bedrock.declaration.member import MemberMixin
from bedrock.declaration.tree.node.declaration.file import FileDeclarationNode


class MemoryOrder(MemberMixin):
    value: int
    description: str


class MemoryOrderTable(BaseModel):
    model_config = CONTENT_CONFIG

    orders: Items[MemoryOrder]


class MemoryOrders(FileDeclarationNode[MemoryOrderTable]):
    file_name = "memory_order.yaml"
