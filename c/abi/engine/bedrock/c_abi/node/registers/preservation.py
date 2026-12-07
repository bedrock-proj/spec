"""`preservation.yaml` under `registers/` as a node: which registers a call preserves."""

from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Self

from bedrock.c_abi.declaration.registers.preservation import RegisterPreservationDeclaration
from bedrock.isa.node.register.reference_set import NodeRegisterReferenceSet
from bedrock.node.failure import NodeFailure
from bedrock.node.main import Node
from bedrock.node.reference import NodeReference
from bedrock.node.tree import SpecificationTree


@dataclass(frozen=True, slots=True, kw_only=True)
class RegisterPreservationNode(Node):
    """The preserved and the volatile registers, each a register or members of a register group."""

    declaration: RegisterPreservationDeclaration

    @property
    def references(self) -> Iterator[NodeReference]:
        for registers in (*self.declaration.preserved, *self.declaration.volatile):
            yield from NodeRegisterReferenceSet(registers).references

    def check(self, tree: SpecificationTree) -> Iterator[NodeFailure]:
        """A member set names registers of its group."""
        for registers in (*self.declaration.preserved, *self.declaration.volatile):
            yield from NodeRegisterReferenceSet(registers).check_members(tree, self.make_file(self.declaration).path)

    @classmethod
    def of(cls, declaration: RegisterPreservationDeclaration, name: str, directory: Path, module: Path | None) -> Self:
        """The node of `declaration`, read at `directory`."""
        return cls(name=name, directory=directory, module=module, declaration=declaration)
