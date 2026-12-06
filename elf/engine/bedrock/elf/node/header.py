"""`header.yaml` as a node: the ELF header fields."""

from dataclasses import dataclass
from pathlib import Path
from typing import Self

from bedrock.elf.declaration.header import ElfHeaderDeclaration
from bedrock.node.main import Node


@dataclass(frozen=True, slots=True, kw_only=True)
class ElfHeaderNode(Node):
    """The ELF header fields, with no reference to other files."""

    declaration: ElfHeaderDeclaration

    @classmethod
    def of(cls, declaration: ElfHeaderDeclaration, name: str, directory: Path, module: Path | None) -> Self:
        """The node of `declaration`, read at `directory`."""
        return cls(name=name, directory=directory, module=module, declaration=declaration)
