from __future__ import annotations

from bedrock.instruction.operand import Operand
from bedrock.instruction.operand.access import Access
from bedrock.instruction.operand.mixin.value_constraint import ValueConstraintMixin
from bedrock.instruction.operand.mixin.width import WidthMixin
from bedrock.register.group_selector import GroupSelectorMixin


class GroupOperand(GroupSelectorMixin, ValueConstraintMixin, WidthMixin, Operand):
    """Selects registers of a group by encoding number."""

    access: Access

    def field_values(self, letter: str, width: int, where: str) -> frozenset[int] | None:
        self.check_field_width(letter, width, where)
        return super().field_values(letter, width, where)
