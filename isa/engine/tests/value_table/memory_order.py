import pathlib

from bedrock.declaration.path import Path
from bedrock.declaration.tree.node.member import MemberNode
from bedrock.declaration.tree.root import NodeRoot
from bedrock.specification import Isa

REPOSITORY = pathlib.Path(__file__).parents[4]


def test_memory_orders_name_each_order_by_path() -> None:
    root = NodeRoot.load(REPOSITORY, Isa)
    acquire = root.find_node(Path.parse("isa/memory_order#ACQUIRE"))
    assert isinstance(acquire, MemberNode)
    assert acquire.content.value == 1
