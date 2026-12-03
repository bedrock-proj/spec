from __future__ import annotations

from collections.abc import Sequence
from typing import ClassVar, Literal

from bedrock.cpuid.leaf import CpuidLeaf
from bedrock.errors import LoadError
from bedrock.instruction.operand import Operand
from bedrock.instruction.operand.place import Place
from bedrock.ref import Ref
from bedrock.statement.line import Hole, ToOperand
from bedrock.statement.spelled import Spelled, Writing
from bedrock.statement.value import field_integers, integer_name


class CpuidIndexOperand(Operand):
    """A constant that names an index of a CPUID leaf (RDPMC's counter ID is an index of PERFORMANCE_COUNTERS)."""

    places: ClassVar = frozenset({Place.FIELD, Place.PAYLOAD})

    kind: Literal["cpuid_index"]
    leaf: Ref[CpuidLeaf]

    def field_values(self, letter: str, width: int, where: str) -> frozenset[int] | None:
        return frozenset(value for index in self.leaf.get().indices for value in index.span.values())

    def check_field(self, letter: str, width: int, where: str) -> None:
        self.check_bits(width, where)

    def check_bits(self, bits: int, where: str) -> None:
        for index in self.leaf.get().indices:
            if index.span.end >= 1 << bits:
                raise LoadError(f"{where}: {self.name} is {bits} bits; {index.path} does not fit")

    def spelled(self, writing: Writing) -> Sequence[Spelled]:
        values = field_integers(
            writing.bits[self.name],
            self.value_signed(),
            None,
            writing.allowed.get(self.name),
            self.name in writing.payload,
        )
        return [Spelled((Hole(values, (self.name,), into=ToOperand(self.name)),))]

    def value_signed(self) -> bool:
        return False

    def notation(self, bits: int | None) -> str:
        assert bits is not None, "a CPUID index is a field or a payload"
        return integer_name("imm", bits, self.value_signed())

    def summary(self) -> str:
        return f"Index of the CPUID leaf {self.leaf.get().name}"
