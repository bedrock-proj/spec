"""GroupNode: a directory that only holds other nodes and declares nothing itself (`isa`, `isa/event`)."""

import pathlib
from typing import ClassVar, Self

from bedrock.declaration.tree.node import Node


class GroupNode(Node):
    directory_name: ClassVar[str]

    @classmethod
    def load_into(cls, directory: pathlib.Path, parent: Node | None, base: Node | None) -> Self | None:
        """Add the group at `directory/<directory_name>` and what it holds."""
        folder = directory / cls.directory_name
        if not folder.is_dir():
            return None
        group = cls.get_or_create(cls.directory_name, parent)
        group.load_contents(folder, base.get_child(cls.directory_name) if base is not None else None)
        return group
