"""`registers/` of the base module as a node: the register groups and the register formats."""

from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Self

from bedrock.isa.declaration.register.directory import RegisterDirectoryDeclaration
from bedrock.isa.node.register.format import RegisterFormatNode
from bedrock.isa.node.register.group import RegisterGroupNode
from bedrock.node.file import NodeFile
from bedrock.node.item_collection import ItemCollectionNode
from bedrock.node.main import Node


@dataclass(frozen=True, slots=True, kw_only=True)
class RegisterDirectoryNode(Node):
    """The register groups by name, then `formats`."""

    declaration: RegisterDirectoryDeclaration
    groups: Mapping[str, RegisterGroupNode]
    formats: ItemCollectionNode[RegisterFormatNode]

    @property
    def children(self) -> Mapping[str, Node]:
        return {**self.groups, "formats": self.formats}

    @property
    def files(self) -> Iterator[NodeFile]:
        yield self.make_file(self.declaration)
        yield self.make_file(self.declaration.groups)

    @classmethod
    def of(cls, declaration: RegisterDirectoryDeclaration, name: str, directory: Path, module: Path | None) -> Self:
        """The node of `declaration`, read at `directory`."""
        groups = {
            group_name: RegisterGroupNode.of(group, group.registers, group_name, directory / group_name, module)
            for group_name, group in declaration.groups.items.items()
        }
        formats = ItemCollectionNode.of(
            declaration.formats, "formats", directory / "formats", module, RegisterFormatNode.of
        )
        return cls(
            name=name, directory=directory, module=module, declaration=declaration, groups=groups, formats=formats
        )
