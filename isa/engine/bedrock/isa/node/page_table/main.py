"""`page_table.yaml` as a node: the paging formats and descriptors."""

from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Self

from bedrock.declaration.layout.field.main import GenericBitLayoutFieldDeclaration
from bedrock.declaration.named_value import NamedValueDeclaration
from bedrock.isa.declaration.page_table.main import PageTableDeclaration
from bedrock.isa.node.bit_layout import NodeBitLayout
from bedrock.node.main import Node
from bedrock.node.reference import NodeReference


@dataclass(frozen=True, slots=True, kw_only=True)
class PageTableNode(Node):
    """The page table: its root names a control register field, and each format's selector a value of one."""

    declaration: PageTableDeclaration

    @property
    def references(self) -> Iterator[NodeReference]:
        yield NodeReference(self.declaration.root, members=(GenericBitLayoutFieldDeclaration,))
        for format_ in self.declaration.formats:
            yield NodeReference(format_.selector, members=(NamedValueDeclaration,))
        yield from NodeBitLayout(self.declaration.linear_address).references
        for descriptor in self.declaration.descriptors.values():
            yield from NodeBitLayout(descriptor.layout).references

    @classmethod
    def of(cls, declaration: PageTableDeclaration, name: str, directory: Path, module: Path | None) -> Self:
        """The node of `declaration`, read at `directory`."""
        return cls(name=name, directory=directory, module=module, declaration=declaration)
