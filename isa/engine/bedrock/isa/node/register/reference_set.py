"""A set of registers as the nodes of the ABIs read it: one register, or members of a register group."""

from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

from bedrock.declaration.reference import SpecificationReferenceDeclaration
from bedrock.declaration.reference_set.main import SpecificationReferenceSetDeclaration
from bedrock.isa.node.register.group import RegisterGroupNode
from bedrock.isa.node.register.main import RegisterNode
from bedrock.node.failure import NodeFailure
from bedrock.node.reference import NodeReference
from bedrock.node.tree import SpecificationTree


@dataclass(frozen=True, slots=True)
class NodeRegisterReferenceSet:
    """`registers`: a reference to one register, or a member set of a register group."""

    registers: SpecificationReferenceSetDeclaration

    @property
    def references(self) -> Iterator[NodeReference]:
        """The register, or the group of the member set."""
        if isinstance(self.registers, SpecificationReferenceDeclaration):
            yield NodeReference(self.registers, nodes=(RegisterNode,))
        else:
            yield NodeReference(self.registers.collection, nodes=(RegisterGroupNode,))

    def check_members(self, tree: SpecificationTree, path: Path) -> Iterator[NodeFailure]:
        """A member set names registers of its group, every register seen, as from an ABI; a failure is in the file at
        `path`."""
        if isinstance(self.registers, SpecificationReferenceDeclaration):
            return
        group = tree.resolve(self.registers.collection, RegisterGroupNode)
        absent = group.expand(self.registers.members, None)[1]
        if absent:
            yield NodeFailure(path, "member_unresolved", f"{absent} are no registers of {group.name}")
