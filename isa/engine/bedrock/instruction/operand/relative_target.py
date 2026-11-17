from __future__ import annotations

from typing import ClassVar, Literal

from bedrock.instruction.operand import Operand
from bedrock.instruction.operand.mixin.value_constraint import ValueConstraintMixin
from bedrock.instruction.operand.place import Place


class RelativeTargetOperand(ValueConstraintMixin, Operand):
    """A signed branch displacement from the instruction's PC."""

    places: ClassVar = frozenset({Place.FIELD, Place.PAYLOAD})

    kind: Literal["relative_target"]

    def notation(self, bits: int | None) -> str:
        return f"imm{bits}s"

    def summary(self) -> str:
        return "Signed displacement from the instruction address"
