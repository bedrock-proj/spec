"""`section_flags.yaml` as a node: the section flags."""

from dataclasses import dataclass
from pathlib import Path
from typing import Self

from bedrock.elf.declaration.section_flags import SectionFlagsDeclaration
from bedrock.node.main import Node


@dataclass(slots=True, kw_only=True)
class SectionFlagsNode(Node[SectionFlagsDeclaration]):
    """The section flags, with no reference to other files."""

    @classmethod
    def of(cls, declaration: SectionFlagsDeclaration, name: str, directory: Path, module: Path | None) -> Self:
        """The node of `declaration`, read at `directory`."""
        return cls(name=name, directory=directory, module=module, declaration=declaration)
