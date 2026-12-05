import pathlib
from collections.abc import Callable

import pytest

from bedrock.declaration.tree.node.collection import CollectionNode
from bedrock.declaration.tree.node.declaration import DeclarationNode
from bedrock.declaration.tree.node.group import GroupNode
from bedrock.declaration.tree.root import NodeRoot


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
    return GroupNode("isa", NodeRoot())


@pytest.fixture
def add_extension(isa: GroupNode, addressed: type[CollectionNode]) -> Callable[[str], DeclarationNode]:
    """Add an extension declaration under `isa/extensions` and return it."""

    def add(name: str) -> DeclarationNode:
        return DeclarationNode(name, addressed.get_or_create("extensions", isa, owner=isa.owner))

    return add
