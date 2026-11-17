from __future__ import annotations

from enum import StrEnum
from typing import ClassVar, Literal

from bedrock.instruction.operand import Operand
from bedrock.instruction.operand.access import Access
from bedrock.instruction.operand.mixin.value_constraint import ValueConstraintMixin
from bedrock.instruction.operand.mixin.width import WidthMixin
from bedrock.instruction.operand.place import Place


class ImmediateValue(StrEnum):
    """How the instruction reads the value (manual Table 5-3): a number, a choice among assigned values, or bits."""

    INTEGER = "integer"
    ENUMERATION = "enumeration"
    BITMAP = "bitmap"


class ImmediateOperand(ValueConstraintMixin, WidthMixin, Operand):
    """An encoded value. In a field its width is the field's; in a payload each variant of the form gives its bits.
    Assembler syntax writes an integer by its width (imm6, <imm16s> as a payload) and any other value by the operand's
    name (pt_level).
    """

    places: ClassVar = frozenset({Place.FIELD, Place.PAYLOAD})

    kind: Literal["immediate"]
    signed: bool
    access: Access
    value: ImmediateValue = ImmediateValue.INTEGER

    def notation(self, bits: int | None) -> str:
        if self.value is not ImmediateValue.INTEGER:
            return self.name
        return f"imm{bits}{'s' if self.signed else ''}"

    def summary(self) -> str:
        if self.value is ImmediateValue.ENUMERATION:
            return "Enumerated value"
        if self.value is ImmediateValue.BITMAP:
            return "Bitmap"
        return "Signed immediate" if self.signed else "Unsigned immediate"
