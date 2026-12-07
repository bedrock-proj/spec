"""`tcb.yaml` as a node: the thread control block."""

from dataclasses import dataclass
from pathlib import Path
from typing import Self

from bedrock.elf.declaration.tcb import TcbDeclaration
from bedrock.node.main import Node


@dataclass(slots=True, kw_only=True)
class TcbNode(Node[TcbDeclaration]):
    """The thread control block, with no reference to other files."""

    @classmethod
    def of(cls, declaration: TcbDeclaration, name: str, directory: Path, module: Path | None) -> Self:
        """The node of `declaration`, read at `directory`."""
        return cls(name=name, directory=directory, module=module, declaration=declaration)
