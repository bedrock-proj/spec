from __future__ import annotations

from collections.abc import Sequence
from typing import ClassVar, Literal

from bedrock.ea.address import ADDRESS_BITS
from bedrock.instruction.operand import Operand
from bedrock.instruction.operand.mixin.number import NumberMixin
from bedrock.instruction.operand.place import Place
from bedrock.statement.line import Hole
from bedrock.statement.spelled import Spelled, Writing
from bedrock.statement.value import field_integers


class DisplacementOperand(NumberMixin, Operand):
    """A payload displacement that an address operand adds. A signed one is sign-extended; disp64 is exact."""

    places: ClassVar = frozenset({Place.PAYLOAD})

    kind: Literal["displacement"]

    def notation(self, bits: int | None) -> str:
        return f"disp{bits}{'s' if self.signed else ''}"

    def spelled(self, writing: Writing) -> Sequence[Spelled]:
        """An expression at width 64, as every displacement."""
        values = field_integers(writing.bits[self.name], self.signed, ADDRESS_BITS, None, unknown=True)
        return [Spelled((Hole(values, (self.name,)),))]

    def summary(self) -> str:
        return "Signed displacement" if self.signed else "Unsigned displacement"
