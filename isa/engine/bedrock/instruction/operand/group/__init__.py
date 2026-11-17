from __future__ import annotations

from bedrock.errors import LoadError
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

    def _group_notation(self, notation: str | None, field: str) -> str:
        if notation is None:
            raise LoadError(f"{self.group.path} has no {field}, so {self.name} has no assembler syntax")
        return notation
