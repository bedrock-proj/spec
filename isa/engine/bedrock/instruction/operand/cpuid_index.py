from __future__ import annotations

from collections.abc import Sequence
from typing import ClassVar, Literal

from bedrock.cpuid.leaf import CpuidLeaf
from bedrock.errors import LoadError
from bedrock.instruction.operand import Operand
from bedrock.instruction.operand.place import Place
from bedrock.ref import Ref
from bedrock.statement.line import Hole
from bedrock.statement.spelled import Spelled, Writing
from bedrock.statement.value import field_integers
from bedrock.value_set import ValueRange


class CpuidIndexOperand(Operand):
    """A constant that names an index of a CPUID leaf (RDPMC's counter ID is an index of PERFORMANCE_COUNTERS)."""

    places: ClassVar = frozenset({Place.FIELD, Place.PAYLOAD})

    kind: Literal["cpuid_index"]
    leaf: Ref[CpuidLeaf]

    def field_values(self, letter: str, width: int, where: str) -> frozenset[int] | None:
        self.check_bits(width, where)
        return frozenset(value for index in self.leaf.get().indices for value in _values(index.index))

    def check_bits(self, bits: int, where: str) -> None:
        for index in self.leaf.get().indices:
            if max(_values(index.index)) >= 1 << bits:
                raise LoadError(f"{where}: {self.name} is {bits} bits; {index.path} does not fit")

    def spelled(self, writing: Writing) -> Sequence[Spelled]:
        values = field_integers(
            writing.bits[self.name], False, None, writing.allowed.get(self.name), self.name in writing.payload
        )
        return [Spelled((Hole(values, (self.name,)),))]

    def notation(self, bits: int | None) -> str:
        return f"imm{bits}"

    def summary(self) -> str:
        return f"Index of the CPUID leaf {self.leaf.get().name}"


def _values(index: int | ValueRange) -> range:
    return range(index, index + 1) if isinstance(index, int) else range(index.start, index.end + 1)
