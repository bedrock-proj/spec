"""`memory_order.yaml` of the C ABI as a node: how each C memory order lowers."""

from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Self

from bedrock.c_abi.declaration.memory_order import CMemoryOrdersDeclaration
from bedrock.declaration.named_value import NamedValueDeclaration
from bedrock.declaration.reference import SpecificationReferenceDeclaration
from bedrock.isa.node.instruction.main import InstructionNode
from bedrock.node.main import Node
from bedrock.node.reference import NodeReference


@dataclass(frozen=True, slots=True, kw_only=True)
class CMemoryOrdersNode(Node):
    """The C memory orders: each names an order of the instruction set and the instructions around a load, a store
    and a fence."""

    declaration: CMemoryOrdersDeclaration

    @property
    def references(self) -> Iterator[NodeReference]:
        for lowering in self.declaration.orders.values():
            yield NodeReference(lowering.instruction_order, members=(NamedValueDeclaration,))
            for access in (lowering.load, lowering.store):
                if access != "unavailable":
                    for instruction in access:
                        if isinstance(instruction, SpecificationReferenceDeclaration):
                            yield NodeReference(instruction, nodes=(InstructionNode,))
            for instruction in lowering.fence:
                yield NodeReference(instruction, nodes=(InstructionNode,))

    @classmethod
    def of(cls, declaration: CMemoryOrdersDeclaration, name: str, directory: Path, module: Path | None) -> Self:
        """The node of `declaration`, read at `directory`."""
        return cls(name=name, directory=directory, module=module, declaration=declaration)
