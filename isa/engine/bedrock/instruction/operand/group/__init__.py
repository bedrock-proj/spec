from __future__ import annotations

from collections.abc import Sequence

from bedrock.errors import LoadError
from bedrock.instruction.operand import Operand
from bedrock.instruction.operand.mixin.width import WidthMixin
from bedrock.register.group_selector import GroupSelectorMixin
from bedrock.statement.spelled import Spelled, Writing, register_hole
from bedrock.value_constraint import ValueConstraintMixin


class GroupOperand(GroupSelectorMixin, ValueConstraintMixin, WidthMixin, Operand):
    """Selects registers of a group by encoding number."""

    def field_values(self, letter: str, width: int, where: str) -> frozenset[int] | None:
        self.check_field_width(letter, width, where)
        return super().field_values(letter, width, where)

    def spelled(self, writing: Writing) -> Sequence[Spelled]:
        hole = register_hole(self.group.get(), writing.allowed.get(self.name), (self.name,), self.per_value)
        return [Spelled((hole,))]

    def named_width(self, size: int | None, where: str) -> int | str:
        """The operand's own width, or else the width of a register of its group."""
        own = self.value_bits(size, where)
        return own if own is not None else self.group.get().width

    def _group_notation(self, notation: str | None, field: str) -> str:
        if notation is None:
            raise LoadError(f"{self.group.path} has no {field}, so {self.name} has no assembler syntax")
        return notation
