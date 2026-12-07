"""`landing.yaml` as a node: the instructions an indirect control transfer may land on."""

from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Self

from bedrock.cfi.declaration.landing import ControlTransferLandingDeclaration
from bedrock.isa.node.instruction.main import InstructionNode
from bedrock.node.main import Node
from bedrock.node.reference import NodeReference


@dataclass(frozen=True, slots=True, kw_only=True)
class ControlTransferLandingNode(Node):
    """The instructions that pass the landing check, each an instruction node."""

    declaration: ControlTransferLandingDeclaration

    @property
    def references(self) -> Iterator[NodeReference]:
        for instruction in self.declaration.instructions:
            yield NodeReference(instruction, nodes=(InstructionNode,))

    @classmethod
    def of(
        cls, declaration: ControlTransferLandingDeclaration, name: str, directory: Path, module: Path | None
    ) -> Self:
        """The node of `declaration`, read at `directory`."""
        return cls(name=name, directory=directory, module=module, declaration=declaration)
