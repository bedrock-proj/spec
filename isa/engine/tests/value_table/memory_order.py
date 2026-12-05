import pathlib

from bedrock.declaration.path import Path
from bedrock.declaration.tree.node.group import GroupNode
from bedrock.declaration.tree.node.member import MemberNode
from bedrock.declaration.tree.root import NodeRoot
from bedrock.value_table.memory_order import MemoryOrders

REPOSITORY = pathlib.Path(__file__).parents[4]


def test_memory_orders_name_each_order_by_path() -> None:
    root = NodeRoot()
    isa = root.add_group(GroupNode("isa", None))
    MemoryOrders.load_into(REPOSITORY / "isa", isa, None)
    orders = isa.get_child("memory_order")
    assert isinstance(orders, MemoryOrders)
    orders.parse_content()
    acquire = root.find_node(Path.parse("isa/memory_order#ACQUIRE"))
    assert isinstance(acquire, MemberNode)
    assert acquire.content.value == 1
