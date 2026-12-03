from __future__ import annotations

from typing import ClassVar, Literal

from bedrock.instruction.operand import Operand
from bedrock.instruction.operand.mixin.number import NumberMixin
from bedrock.instruction.operand.place import Place
from bedrock.notation import integer_name


class DisplacementOperand(NumberMixin, Operand):
    """A payload displacement that an address operand adds. A signed one is sign-extended; disp64 is exact."""

    places: ClassVar = frozenset({Place.PAYLOAD})

    kind: Literal["displacement"]

    def notation(self, bits: int | None) -> str:
        assert bits is not None, "a displacement is a payload"
        return integer_name("disp", bits, self.value_signed())

    def summary(self) -> str:
        return "Signed displacement" if self.signed else "Unsigned displacement"
