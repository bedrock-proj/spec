from __future__ import annotations

from typing import ClassVar, Literal

from bedrock.instruction.operand import Operand
from bedrock.instruction.operand.access import Access
from bedrock.instruction.operand.mixin.value_constraint import ValueConstraintMixin
from bedrock.instruction.operand.mixin.width import WidthMixin
from bedrock.instruction.operand.place import Place


class ImmediateOperand(ValueConstraintMixin, WidthMixin, Operand):
    """An integer value. In a field its width is the field's; in a payload each variant of the form gives its bits."""

    places: ClassVar = frozenset({Place.FIELD, Place.PAYLOAD})

    kind: Literal["immediate"]
    signed: bool
    access: Access
