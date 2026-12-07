"""`dwarf.yaml` as a node: the DWARF register numbers."""

from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Self

from bedrock.elf.declaration.dwarf import DwarfDeclaration
from bedrock.isa.node.register.main import RegisterNode
from bedrock.isa.node.register.reference_set import NodeRegisterReferenceSet
from bedrock.node.failure import NodeFailure
from bedrock.node.main import Node
from bedrock.node.reference import NodeReference

if TYPE_CHECKING:
    from bedrock.node.tree import SpecificationTree


@dataclass(frozen=True, slots=True, kw_only=True)
class DwarfNode(Node):
    """The DWARF numbers: the return address column and each run of registers name registers, one by one or as
    members of a group."""

    declaration: DwarfDeclaration

    @property
    def references(self) -> Iterator[NodeReference]:
        yield NodeReference(self.declaration.return_address, nodes=(RegisterNode,))
        for number in self.declaration.numbers:
            if number.registers is not None:
                yield from NodeRegisterReferenceSet(number.registers).references

    def check(self, tree: "SpecificationTree") -> Iterator[NodeFailure]:
        """A run's member set names registers of its group."""
        for number in self.declaration.numbers:
            if number.registers is not None:
                yield from NodeRegisterReferenceSet(number.registers).check_members(
                    tree, self.make_file(self.declaration).path
                )

    @classmethod
    def of(cls, declaration: DwarfDeclaration, name: str, directory: Path, module: Path | None) -> Self:
        """The node of `declaration`, read at `directory`."""
        return cls(name=name, directory=directory, module=module, declaration=declaration)
