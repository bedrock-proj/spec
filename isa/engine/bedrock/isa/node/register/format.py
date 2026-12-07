"""`format.yaml` as a node: a register format that layouts refer to."""

from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Self

from bedrock.declaration.main import Declaration
from bedrock.isa.declaration.register.format import RegisterFormatDeclaration
from bedrock.isa.node.bit_layout import NodeBitLayout
from bedrock.node.main import Node
from bedrock.node.reference import NodeReference

if TYPE_CHECKING:
    from bedrock.node.tree import SpecificationTree


@dataclass(frozen=True, slots=True, kw_only=True)
class RegisterFormatNode(Node):
    """A register format: `#<field>` is a field of its layout, and `#<field>.<value>` a value of that field."""

    declaration: RegisterFormatDeclaration

    def find_member(self, names: Sequence[str], tree: "SpecificationTree") -> Declaration | None:
        return NodeBitLayout(self.declaration.layout).find_member(names, tree)

    @property
    def references(self) -> Iterator[NodeReference]:
        return NodeBitLayout(self.declaration.layout).references

    @classmethod
    def of(cls, declaration: RegisterFormatDeclaration, name: str, directory: Path, module: Path | None) -> Self:
        """The node of `declaration`, read at `directory`."""
        return cls(name=name, directory=directory, module=module, declaration=declaration)
