"""How a C atomic operation lowers (U-151): to one instruction, or to a closed pattern that uses an instruction. The
native atomic primitives and the fetch read-modify-write operations are collections of such lowerings (U-147).
"""

from __future__ import annotations

from collections.abc import Iterable
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict

from bedrock.collection import Collection
from bedrock.collection.layout.directory import DirectoryLayout
from bedrock.entity import Entity
from bedrock.errors import LoadError
from bedrock.instruction import Instruction
from bedrock.key.name import Name
from bedrock.key.scope import CollectionScope
from bedrock.loader.context import LoadContext
from bedrock.loader.kind import CollectionKind
from bedrock.loader.registry import Registry
from bedrock.operand_table.memory_order import MemoryOrderTable
from bedrock.ref import Ref


class Pattern(StrEnum):
    """The closed sequences that a lowering can name."""

    # The access with the C order's load or store sequence around it.
    ORDERED_ACCESS = "ordered_access"
    # A loop that reads the value and retries the compare-and-exchange until it succeeds.
    CAS_LOOP = "cas_loop"


class InstructionLowering(BaseModel):
    """One atomic instruction with the C order's instruction order."""

    model_config = ConfigDict(extra="forbid")

    mnemonic: Ref[Instruction]

    def instruction(self) -> Instruction:
        return self.mnemonic.get()

    def atomic(self) -> bool:
        return True


class PatternLowering(BaseModel):
    model_config = ConfigDict(extra="forbid")

    pattern: Pattern
    uses: Ref[Instruction]

    def instruction(self) -> Instruction:
        return self.uses.get()

    def atomic(self) -> bool:
        """The instruction must be atomic: a CAS loop retries an atomic compare-and-exchange."""
        return self.pattern is Pattern.CAS_LOOP


type Lowering = InstructionLowering | PatternLowering


class AtomicLowering(Entity):
    """A C atomic operation, its baseline lowering, and the lowerings that optional instruction groups allow. Each
    alternative is available where its instruction is (its CPUID requirements).
    """

    description: str
    lowering: Lowering
    alternatives: list[Lowering] = []

    def lowerings(self) -> list[Lowering]:
        return [self.lowering, *self.alternatives]


def _check_atomic(registry: Registry, lowerings: Iterable[AtomicLowering]) -> None:
    table = registry.one(MemoryOrderTable)
    for operation in lowerings:
        for lowering in operation.lowerings():
            instruction = lowering.instruction()
            if lowering.atomic() and not instruction.selects(table):
                raise LoadError(f"{operation.path}: {instruction.path} has no memory-order operand")


class AtomicLoweringKind(CollectionKind[Any, AtomicLowering]):
    def check(self, context: LoadContext, owner: Any, lowerings: Collection[Any, AtomicLowering]) -> None:
        _check_atomic(context.registry, lowerings)


class RmwLoweringKind(CollectionKind[Any, AtomicLowering]):
    """A fetch read-modify-write lowers only to one atomic instruction or a CAS loop."""

    def check(self, context: LoadContext, owner: Any, lowerings: Collection[Any, AtomicLowering]) -> None:
        for operation in lowerings:
            for lowering in operation.lowerings():
                if isinstance(lowering, PatternLowering) and lowering.pattern is Pattern.ORDERED_ACCESS:
                    raise LoadError(f"{operation.path}: a read-modify-write is not an ordered access")
        _check_atomic(context.registry, lowerings)


ATOMIC_PRIMITIVES = AtomicLoweringKind(
    "atomic_primitives",
    DirectoryLayout("atomic_primitives", "primitive", "primitive"),
    Collection[Name[CollectionScope], AtomicLowering],
)
RMW_LOWERINGS = RmwLoweringKind(
    "rmw_lowerings",
    DirectoryLayout("rmw_lowerings", "lowering", "lowering"),
    Collection[Name[CollectionScope], AtomicLowering],
)
