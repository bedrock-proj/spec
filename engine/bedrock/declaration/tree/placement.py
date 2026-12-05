"""Placement: where a node class reads its declarations from, what they add to, and who owns the nodes they make."""

import pathlib
from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from bedrock.declaration.tree.node import Node


@dataclass(frozen=True)
class Placement:
    directory: pathlib.Path
    base: "Node | None"
    """The node at the place of the parent in the declarations that `directory` adds to, or `None`."""
    owner: "Node"
    """The owner of the nodes that the declarations in `directory` make."""
