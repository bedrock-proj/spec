import pathlib

from bedrock.c_abi.specification import CDirectory
from bedrock.declaration.path import Path
from bedrock.declaration.tree.node.declaration import DeclarationNode
from bedrock.declaration.tree.node.member import MemberNode
from bedrock.declaration.tree.root import NodeRoot
from bedrock.elf.specification import ElfAbi

REPOSITORY = pathlib.Path(__file__).parents[4]


def test_whole_repository_loads() -> None:
    root = NodeRoot.load(REPOSITORY, CDirectory)
    declarations = [node for node in root.walk() if isinstance(node, DeclarationNode)]
    assert ([child.name for child in root.children], len(declarations)) == (["isa", "elf", "c"], 879)


def test_extension_register_in_a_base_group_belongs_to_the_extension() -> None:
    root = NodeRoot.load(REPOSITORY, CDirectory)
    fflags = root.find_node(Path.parse("isa/registers/STATE/FFLAGS"))
    assert fflags.owner is root.find_node(Path.parse("isa/extensions/FP"))


def test_memory_orders_are_parsed() -> None:
    root = NodeRoot.load(REPOSITORY, CDirectory)
    acquire = root.find_node(Path.parse("isa/memory_order#ACQUIRE"))
    assert isinstance(acquire, MemberNode)
    assert acquire.content.value == 1


def test_elf_abi_loads_with_the_isa_only() -> None:
    root = NodeRoot.load(REPOSITORY, ElfAbi)
    assert [child.name for child in root.children] == ["isa", "elf"]
