from __future__ import annotations

from typing import ClassVar, Literal

from bedrock.instruction.operand import Operand
from bedrock.instruction.operand.mixin.number import NumberMixin
from bedrock.instruction.operand.place import Place


class DisplacementOperand(NumberMixin, Operand):
    """A payload displacement that an address operand adds. A signed one is sign-extended; disp64 is exact."""

    places: ClassVar = frozenset({Place.PAYLOAD})

    kind: Literal["displacement"]

    def notation(self, bits: int | None) -> str:
        return f"disp{bits}{'s' if self.signed else ''}"

    def summary(self) -> str:
        return "Signed displacement" if self.signed else "Unsigned displacement"
