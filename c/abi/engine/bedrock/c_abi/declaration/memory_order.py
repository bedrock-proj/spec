"""`memory_order.yaml` of the C ABI: how each C memory order lowers."""

from collections.abc import Mapping, Sequence
from typing import Literal

from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.declaration.main import Declaration
from bedrock.declaration.reference import SpecificationReferenceDeclaration

# `access` stands for the load or store itself among the instructions around it.
type _Instructions = Sequence[Literal["access"] | SpecificationReferenceDeclaration]


class CMemoryOrderLoweringDeclaration(Declaration):
    """The instruction's order, and the instructions of a load, a store and a fence in this order.

    `unavailable`: a load or store cannot have this order.
    """

    instruction_order: SpecificationReferenceDeclaration
    load: Literal["unavailable"] | _Instructions
    store: Literal["unavailable"] | _Instructions
    fence: Sequence[SpecificationReferenceDeclaration]


class CMemoryOrdersDeclaration(DirectoryDeclaration):
    """The C memory orders by their names in C."""

    FILE = "memory_order.yaml"

    orders: Mapping[str, CMemoryOrderLoweringDeclaration]
