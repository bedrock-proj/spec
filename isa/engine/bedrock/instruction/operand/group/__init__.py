from __future__ import annotations

from collections.abc import Sequence
from typing import ClassVar

from bedrock.errors import LoadError
from bedrock.instruction.operand import Operand
from bedrock.instruction.operand.mixin.width import WidthMixin
from bedrock.register.group_selector import GroupSelectorMixin
from bedrock.register.width import WidthRule
from bedrock.statement.line import ToOperand
from bedrock.statement.spelled import Spelled, Writing, register_hole
from bedrock.value_constraint import ValueConstraintMixin


class GroupOperand(GroupSelectorMixin, ValueConstraintMixin, WidthMixin, Operand):
    """Selects registers of a group by encoding number."""

    # The field of the group that writes the operand in assembler syntax.
    syntax_field: ClassVar[str]

    def check_field(self, letter: str, width: int, where: str) -> None:
        self.check_field_width(letter, width, where)

    def group_syntax(self) -> str | None:
        """How the group writes the operand in assembler syntax; None when the group has no syntax_field."""
        raise NotImplementedError

    def check_syntax(self, where: str) -> None:
        """The group writes the operand in assembler syntax. Needs resolved references."""
        if self.group_syntax() is None:
            raise LoadError(f"{self.group.path} has no {self.syntax_field}, so {self.name} has no assembler syntax")

    def notation(self, bits: int | None) -> str:
        notation = self.group_syntax()
        assert notation is not None, "check_syntax found the group's notation while loading"
        return notation

    def spelled(self, writing: Writing) -> Sequence[Spelled]:
        hole = register_hole(
            self.group.get(), writing.allowed.get(self.name), (self.name,), self.per_value, into=ToOperand(self.name)
        )
        return [Spelled((hole,))]

    def named_width(self, size: int | None, where: str) -> int | WidthRule | None:
        """The operand's own width, or else the width of a register of its group."""
        own = self.value_bits(size, where)
        if own is not None:
            return own
        group = self.group.get()
        return group.bits if group.bits is not None else group.rule
