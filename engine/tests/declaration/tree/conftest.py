import pathlib
from collections.abc import Callable

import pytest

from bedrock.declaration.member import MemberMixin
from bedrock.declaration.tree.node import Node
from bedrock.declaration.tree.node.collection import CollectionNode
from bedrock.declaration.tree.node.declaration import DeclarationNode
from bedrock.declaration.tree.node.group import GroupNode
from bedrock.declaration.tree.node.member import MemberNode
from bedrock.declaration.tree.root import NodeRoot

SAMPLE_PATHS = [
    "isa",
    "isa/registers/GENERAL/R0",
    "isa/registers/STATE/FFLAGS",
    "isa/cpuid/classes/IMPLEMENTATION/ADDRESS_WIDTHS/PARAMETERS#PABITS",
    "isa/page_table#LEAF.AM.RX",
    "isa/extensions/FP/registers/FLOAT",
    "c/abi/types",
]


def pytest_generate_tests(metafunc: pytest.Metafunc) -> None:
    if "sample_path" in metafunc.fixturenames:
        metafunc.parametrize("sample_path", SAMPLE_PATHS)


class _Addressed(CollectionNode):
    addressed = True


class _Unaddressed(CollectionNode):
    addressed = False


@pytest.fixture
def sample_tree() -> tuple[NodeRoot, dict[str, Node]]:
    """A cut-down tree in the layout of the declarations, with its nodes by their path in the declarations."""
    root = NodeRoot()
    isa = root.add_group(GroupNode("isa", None))
    registers = _Addressed("registers", isa)
    general = DeclarationNode("GENERAL", registers)
    r0 = DeclarationNode("R0", general)
    state = DeclarationNode("STATE", registers)
    fflags = DeclarationNode("FFLAGS", state)
    implementation = DeclarationNode("IMPLEMENTATION", _Addressed("classes", GroupNode("cpuid", isa)))
    address_widths = DeclarationNode("ADDRESS_WIDTHS", _Unaddressed("leaves", implementation))
    parameters = DeclarationNode("PARAMETERS", _Unaddressed("indices", address_widths))
    pabits = MemberNode(MemberMixin(name="PABITS"), parameters)
    page_table = DeclarationNode("page_table", isa)
    leaf = MemberNode(MemberMixin(name="LEAF"), page_table)
    access = MemberNode(MemberMixin(name="AM"), leaf)
    rx = MemberNode(MemberMixin(name="RX"), access)
    fp = DeclarationNode("FP", _Addressed("extensions", isa))
    float_group = DeclarationNode("FLOAT", _Addressed("registers", fp))
    types = DeclarationNode("types", GroupNode("abi", root.add_group(GroupNode("c", None))))
    nodes = [isa, r0, fflags, pabits, rx, float_group, types]
    return root, dict(zip(SAMPLE_PATHS, nodes, strict=True))


@pytest.fixture
def write_files(tmp_path: pathlib.Path) -> Callable[[dict[str, str]], pathlib.Path]:
    """Write files under a fresh directory, by their path relative to it, and return the directory."""

    def write(files: dict[str, str]) -> pathlib.Path:
        for name, text in files.items():
            file = tmp_path / name
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text(text)
        return tmp_path

    return write


@pytest.fixture
def isa() -> GroupNode:
    return NodeRoot().add_group(GroupNode("isa", None))


@pytest.fixture
def addressed() -> type[CollectionNode]:
    """A collection class whose name is a path part."""
    return _Addressed


@pytest.fixture
def unaddressed() -> type[CollectionNode]:
    """A collection class whose elements a path names directly."""
    return _Unaddressed


@pytest.fixture
def add_extension(isa: GroupNode) -> Callable[[str], DeclarationNode]:
    """Add an extension declaration under `isa/extensions` and return it."""

    def add(name: str) -> DeclarationNode:
        return DeclarationNode(name, _Addressed.get_or_create("extensions", isa))

    return add
