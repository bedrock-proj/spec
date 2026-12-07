"""`index.yaml` as a node: the word one or more indices of a CPUID leaf return."""

from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Self

from bedrock.declaration.main import Declaration
from bedrock.isa.declaration.cpuid.index import CpuidIndexDeclaration
from bedrock.isa.node.bit_layout import NodeBitLayout
from bedrock.node.main import Node
from bedrock.node.reference import NodeReference

if TYPE_CHECKING:
    from bedrock.node.tree import SpecificationTree


@dataclass(frozen=True, slots=True, kw_only=True)
class CpuidIndexNode(Node):
    """A CPUID index: `#<field>` is a field of the word it returns."""

    declaration: CpuidIndexDeclaration

    def find_member(self, names: Sequence[str], tree: "SpecificationTree") -> Declaration | None:
        return NodeBitLayout(self.declaration.layout).find_member(names, tree)

    @property
    def references(self) -> Iterator[NodeReference]:
        return NodeBitLayout(self.declaration.layout).references

    @classmethod
    def of(cls, declaration: CpuidIndexDeclaration, name: str, directory: Path, module: Path | None) -> Self:
        """The node of `declaration`, read at `directory`."""
        return cls(name=name, directory=directory, module=module, declaration=declaration)
