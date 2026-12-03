from __future__ import annotations

from collections.abc import Sequence
from typing import ClassVar, Literal

from bedrock.instruction.operand import Operand
from bedrock.instruction.operand.place import Place
from bedrock.statement.line import Hole
from bedrock.statement.spelled import Spelled, Writing
from bedrock.statement.value import Integers


class FixedImmediateOperand(Operand):
    """A value the form fixes (the 8 of ADD.Q 8, SP)."""

    places: ClassVar = frozenset({Place.FIXED})

    kind: Literal["value"]
    value: int

    def notation(self, bits: int | None) -> str:
        return str(self.value)

    def spelled(self, writing: Writing) -> Sequence[Spelled]:
        return [Spelled((Hole(Integers.point(self.value), (self.name,)),))]

    def summary(self) -> str:
        return f"The value {self.value}"
