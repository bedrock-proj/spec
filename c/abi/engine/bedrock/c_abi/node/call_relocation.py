"""`call_relocation.yaml` as a node: the call instruction and the relocation of each call form."""

from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Self

from bedrock.c_abi.declaration.call_relocation import CallRelocationDeclaration
from bedrock.elf.node.relocation.main import RelocationNode
from bedrock.isa.node.instruction.main import InstructionNode
from bedrock.node.main import Node
from bedrock.node.reference import NodeReference


@dataclass(frozen=True, slots=True, kw_only=True)
class CallRelocationNode(Node):
    """The call instruction, and a relocation for each form of a call."""

    declaration: CallRelocationDeclaration

    @property
    def references(self) -> Iterator[NodeReference]:
        yield NodeReference(self.declaration.instruction, nodes=(InstructionNode,))
        forms = self.declaration.forms
        for relocation in (forms.direct, forms.direct_short, forms.plt, forms.plt_short, forms.plt_address):
            yield NodeReference(relocation, nodes=(RelocationNode,))

    @classmethod
    def of(cls, declaration: CallRelocationDeclaration, name: str, directory: Path, module: Path | None) -> Self:
        """The node of `declaration`, read at `directory`."""
        return cls(name=name, directory=directory, module=module, declaration=declaration)
