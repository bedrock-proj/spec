"""`class.yaml` under `cpuid/` as a node: a CPUID class and its leaves."""

from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Self

from bedrock.isa.declaration.cpuid.class_ import CpuidClassDeclaration
from bedrock.isa.node.cpuid.leaf import CpuidLeafNode
from bedrock.node.file import NodeFile
from bedrock.node.item_collection import ItemCollectionNode
from bedrock.node.main import Node


@dataclass(frozen=True, slots=True, kw_only=True)
class CpuidClassNode(Node):
    """A CPUID class: its leaves, listed beside it, are its children."""

    declaration: CpuidClassDeclaration
    leaves: Mapping[str, CpuidLeafNode]

    @property
    def children(self) -> Mapping[str, Node]:
        return self.leaves

    @property
    def files(self) -> Iterator[NodeFile]:
        yield self.make_file(self.declaration)
        yield self.make_file(self.declaration.leaves)

    @classmethod
    def of(cls, declaration: CpuidClassDeclaration, name: str, directory: Path, module: Path | None) -> Self:
        """The node of `declaration`, read at `directory`."""
        leaves = ItemCollectionNode.build_items(declaration.leaves, directory, module, CpuidLeafNode.of)
        return cls(name=name, directory=directory, module=module, declaration=declaration, leaves=leaves)
