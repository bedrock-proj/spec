"""`got.yaml` as a node: the global offset table."""

from dataclasses import dataclass
from pathlib import Path
from typing import Self

from bedrock.elf.declaration.got import GotDeclaration
from bedrock.node.main import Node


@dataclass(frozen=True, slots=True, kw_only=True)
class GotNode(Node):
    """The global offset table, with no reference to other files."""

    declaration: GotDeclaration

    @classmethod
    def of(cls, declaration: GotDeclaration, name: str, directory: Path, module: Path | None) -> Self:
        """The node of `declaration`, read at `directory`."""
        return cls(name=name, directory=directory, module=module, declaration=declaration)
