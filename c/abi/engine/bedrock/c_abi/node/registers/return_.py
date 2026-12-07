"""`return.yaml` under `registers/` as a node: the registers a value returns in, by class."""

from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Self

from bedrock.c_abi.declaration.registers.return_ import RegisterReturnDeclaration
from bedrock.declaration.main import Declaration
from bedrock.isa.node.register.main import RegisterNode
from bedrock.isa.node.register.reference_set import NodeRegisterReferenceSet
from bedrock.node.failure import NodeFailure
from bedrock.node.main import Node
from bedrock.node.reference import NodeReference
from bedrock.node.tree import SpecificationTree


@dataclass(frozen=True, slots=True, kw_only=True)
class RegisterReturnNode(Node):
    """The return classes: `#<class>` is a class, whose registers are a register or members of a register group."""

    declaration: RegisterReturnDeclaration

    def find_member(self, names: Sequence[str], tree: SpecificationTree) -> Declaration | None:
        return self.declaration.classes.get(names[0]) if len(names) == 1 else None

    @property
    def references(self) -> Iterator[NodeReference]:
        yield NodeReference(self.declaration.sret_address, nodes=(RegisterNode,))
        for class_ in self.declaration.classes.values():
            yield from NodeRegisterReferenceSet(class_.registers).references

    def check(self, tree: SpecificationTree) -> Iterator[NodeFailure]:
        """A member set names registers of its group."""
        for class_ in self.declaration.classes.values():
            yield from NodeRegisterReferenceSet(class_.registers).check_members(
                tree, self.make_file(self.declaration).path
            )

    @classmethod
    def of(cls, declaration: RegisterReturnDeclaration, name: str, directory: Path, module: Path | None) -> Self:
        """The node of `declaration`, read at `directory`."""
        return cls(name=name, directory=directory, module=module, declaration=declaration)
