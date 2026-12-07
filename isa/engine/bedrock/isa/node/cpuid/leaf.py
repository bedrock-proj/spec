"""`leaf.yaml` as a node: a CPUID leaf and its indices."""

from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Self

from bedrock.isa.declaration.cpuid.leaf import CpuidLeafDeclaration
from bedrock.isa.node.cpuid.index import CpuidIndexNode
from bedrock.node.file import NodeFile
from bedrock.node.item_collection import ItemCollectionNode
from bedrock.node.main import Node


@dataclass(frozen=True, slots=True, kw_only=True)
class CpuidLeafNode(Node):
    """A CPUID leaf: its indices, listed beside it, are its children."""

    declaration: CpuidLeafDeclaration
    indices: Mapping[str, CpuidIndexNode]

    @property
    def children(self) -> Mapping[str, Node]:
        return self.indices

    @property
    def files(self) -> Iterator[NodeFile]:
        yield self.make_file(self.declaration)
        if self.declaration.indices is not None:
            yield self.make_file(self.declaration.indices)

    @classmethod
    def of(cls, declaration: CpuidLeafDeclaration, name: str, directory: Path, module: Path | None) -> Self:
        """The node of `declaration`, read at `directory`."""
        indices: Mapping[str, CpuidIndexNode] = (
            {}
            if declaration.indices is None
            else ItemCollectionNode.build_items(declaration.indices, directory, module, CpuidIndexNode.of)
        )
        return cls(name=name, directory=directory, module=module, declaration=declaration, indices=indices)
