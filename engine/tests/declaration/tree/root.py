from collections.abc import Callable

import pytest

from bedrock.declaration.path import Path
from bedrock.declaration.tree.node import Node
from bedrock.declaration.tree.node.collection import CollectionNode
from bedrock.declaration.tree.node.declaration import DeclarationNode
from bedrock.declaration.tree.node.group import GroupNode
from bedrock.declaration.tree.root import NodeRoot


def test_path_finds_its_node(sample_tree: tuple[NodeRoot, dict[str, Node]], sample_path: str) -> None:
    root, nodes = sample_tree
    assert root.find_node(Path.parse(sample_path)) is nodes[sample_path]


@pytest.mark.parametrize(
    "text",
    [
        pytest.param("isa/cpuid/classes/IMPLEMENTATION/leaves/ADDRESS_WIDTHS", id="unaddressed collection as a part"),
        pytest.param("isa/page_table/LEAF", id="member as a declaration part"),
        pytest.param("isa/registers#GENERAL", id="declaration as an inner name"),
        pytest.param("isa/registers/GENERAL/R1", id="missing node"),
    ],
)
def test_path_that_names_no_node_is_rejected(sample_tree: tuple[NodeRoot, dict[str, Node]], text: str) -> None:
    root, _ = sample_tree
    with pytest.raises(LookupError):
        root.find_node(Path.parse(text))


def test_same_name_in_two_unaddressed_collections_is_ambiguous(
    addressed: type[CollectionNode], unaddressed: type[CollectionNode]
) -> None:
    root = NodeRoot()
    group = DeclarationNode("GENERAL", addressed("registers", root.add_group(GroupNode("isa", None))))
    DeclarationNode("R0", unaddressed("register", group))
    DeclarationNode("R0", unaddressed("alias", group))
    with pytest.raises(LookupError):
        root.find_node(Path.parse("isa/registers/GENERAL/R0"))


def test_path_that_starts_with_no_group_is_rejected(sample_tree: tuple[NodeRoot, dict[str, Node]]) -> None:
    root, _ = sample_tree
    with pytest.raises(LookupError):
        root.find_node(Path.parse("elf/got"))


@pytest.mark.parametrize(
    "second",
    [
        pytest.param(lambda isa: GroupNode("isa", None), id="same name twice"),
        pytest.param(lambda isa: GroupNode("event", isa), id="group below another node"),
    ],
)
def test_group_that_cannot_start_a_path_is_rejected(second: Callable[[GroupNode], GroupNode]) -> None:
    root = NodeRoot()
    isa = root.add_group(GroupNode("isa", None))
    with pytest.raises(ValueError, match="cannot start a path|already starts"):
        root.add_group(second(isa))
