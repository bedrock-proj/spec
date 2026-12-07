"""`atomics.yaml` as a node: how the atomic operations lower to instructions."""

from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Self

from bedrock.c_abi.declaration.atomics import AtomicsDeclaration
from bedrock.isa.node.instruction.main import InstructionNode
from bedrock.node.main import Node
from bedrock.node.reference import NodeReference


@dataclass(frozen=True, slots=True, kw_only=True)
class AtomicsNode(Node):
    """The atomic operations: each lowering and each read-modify-write names an instruction."""

    declaration: AtomicsDeclaration

    @property
    def references(self) -> Iterator[NodeReference]:
        for primitive in self.declaration.primitives:
            yield NodeReference(primitive.lowering.instruction, nodes=(InstructionNode,))
            for alternative in primitive.alternatives:
                yield NodeReference(alternative.instruction, nodes=(InstructionNode,))
        for rmw in self.declaration.rmw:
            yield NodeReference(rmw.instruction, nodes=(InstructionNode,))

    @classmethod
    def of(cls, declaration: AtomicsDeclaration, name: str, directory: Path, module: Path | None) -> Self:
        """The node of `declaration`, read at `directory`."""
        return cls(name=name, directory=directory, module=module, declaration=declaration)
