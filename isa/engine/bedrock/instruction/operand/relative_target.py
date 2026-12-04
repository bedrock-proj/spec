from __future__ import annotations

from typing import ClassVar, Literal

from bedrock.instruction.operand import Operand
from bedrock.instruction.operand.place import Place
from bedrock.notation import integer_name
from bedrock.value_constraint import ValueConstraintMixin


class RelativeTargetOperand(ValueConstraintMixin, Operand):
    """A signed branch displacement from the instruction's PC."""

    places: ClassVar = frozenset({Place.FIELD, Place.PAYLOAD})
    relative: ClassVar = True

    kind: Literal["relative_target"]

    def value_signed(self) -> bool:
        return True

    def notation(self, bits: int | None) -> str:
        assert bits is not None, "a relative target is a field or a payload"
        return integer_name("imm", bits, self.value_signed())

    def summary(self) -> str:
        return "Signed displacement from the instruction address"
