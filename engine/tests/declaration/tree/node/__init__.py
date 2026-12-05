import pathlib
from collections.abc import Callable
from typing import ClassVar

import pytest

from bedrock.declaration.tree.node import Node, Placeable
from bedrock.declaration.tree.node.collection import CollectionNode
from bedrock.declaration.tree.node.declaration import DeclarationNode
from bedrock.declaration.tree.node.declaration.file import FileDeclarationNode
from bedrock.declaration.tree.node.group import GroupNode
from bedrock.declaration.tree.placement import Placement
from bedrock.declaration.tree.root import NodeRoot
from bedrock.declaration.unparsed import Unparsed

WriteFiles = Callable[[dict[str, str]], pathlib.Path]


def test_node_path_follows_its_place_in_the_tree(
    sample_tree: tuple[NodeRoot, dict[str, Node]], sample_path: str
) -> None:
    _, nodes = sample_tree
    assert str(nodes[sample_path].compute_path()) == sample_path


def test_same_name_twice_under_one_parent_is_rejected(isa: GroupNode, addressed: type[CollectionNode]) -> None:
    registers = addressed("registers", isa)
    DeclarationNode("GENERAL", registers)
    with pytest.raises(ValueError, match="appears twice"):
        DeclarationNode("GENERAL", registers)


def test_get_or_create_reuses_a_child_of_the_same_class(isa: GroupNode, addressed: type[CollectionNode]) -> None:
    registers = addressed.get_or_create("registers", isa, owner=isa.owner)
    assert addressed.get_or_create("registers", isa, owner=isa.owner) is registers


class _Sizes(FileDeclarationNode[Unparsed]):
    file_name = "size.yaml"


class _MemoryOrders(FileDeclarationNode[Unparsed]):
    file_name = "memory_order.yaml"


class _Component(GroupNode):
    directory_name = "isa"
    contents: ClassVar[tuple[Placeable, ...]] = (_Sizes,)


class _Base(_Component):
    contents = (_MemoryOrders,)


def test_node_class_adds_its_contents_to_those_of_its_base_classes(write_files: WriteFiles) -> None:
    directory = write_files({"isa/size.yaml": "sizes: []\n", "isa/memory_order.yaml": "orders: []\n"})
    root = NodeRoot()
    _Base.load_into(Placement(directory, None, root), root)
    base = root.get_child("isa")
    assert base is not None
    assert [type(child) for child in base.children] == [_Sizes, _MemoryOrders]
