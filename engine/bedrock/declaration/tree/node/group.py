"""GroupNode: a directory that only holds other nodes and declares nothing itself (`isa`, `isa/event`)."""

import dataclasses
from typing import ClassVar

from bedrock.declaration.tree.node import Node
from bedrock.declaration.tree.placement import Placement


class GroupNode(Node):
    directory_name: ClassVar[str]
    requires: ClassVar[tuple[type["GroupNode"], ...]] = ()
    """The groups that this one reads from, which are loaded before it."""

    @classmethod
    def load_into(cls, placement: Placement, parent: Node) -> None:
        """Add the group at `placement.directory/<directory_name>` and what it holds."""
        folder = placement.directory / cls.directory_name
        if not folder.is_dir():
            return
        group = cls.get_or_create(cls.directory_name, parent, owner=placement.owner)
        base = placement.base.get_child(cls.directory_name) if placement.base is not None else None
        group.load_contents(dataclasses.replace(placement, directory=folder, base=base))
