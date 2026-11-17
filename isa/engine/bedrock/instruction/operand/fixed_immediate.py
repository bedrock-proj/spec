from __future__ import annotations

from typing import ClassVar, Literal

from bedrock.instruction.operand import Operand
from bedrock.instruction.operand.place import Place


class FixedImmediateOperand(Operand):
    """A value the form fixes (the 8 of ADD.Q 8, SP)."""

    places: ClassVar = frozenset({Place.IMPLICIT})

    kind: Literal["value"]
    value: int

    def notation(self, bits: int | None) -> str:
        return str(self.value)

    def summary(self) -> str:
        return f"The value {self.value}"
