"""Operands that split a form into one record per value: the operation size and a table value in the mnemonic."""

from __future__ import annotations

from typing import Any

from bedrock.errors import LoadError
from bedrock.instruction.operand.fixed_size import FixedSizeOperand
from bedrock.instruction.operand.size import SizeOperand
from bedrock.instruction.operand.table import TableOperand
from bedrock.instruction.syntax import SyntaxPlace
from bedrock.tablegen.operand import Choice, Context, OperandRenderer
from bedrock.tablegen.operand.value import immediate_operand

# Where a mnemonic takes the condition of an operand written into it (Jcc, REPcc).
CONDITION = "cc"


def _rows(operand: Any, where: str) -> list[tuple[int, str, Any]]:
    """(value, name, row) of each table row the operand allows, by the row's first name."""
    table = operand.table.get()
    allowed = operand.constrained_values(table.values, table.width, f"{where}: {operand.name}")
    return [(row.value, row.names()[0], row) for row in table.rows if allowed is None or row.value in allowed]


class SizeRenderer(OperandRenderer[SizeOperand]):
    operand_type = SizeOperand

    def choices(self, operand: SizeOperand, context_where: str) -> list[Choice]:
        return [Choice(value, name, row.target) for value, name, row in _rows(operand, context_where)]

    def mnemonic(self, operand: SizeOperand, text: str, choice: Choice) -> str:
        return text + "." + choice.name

    def operand(self, operand: SizeOperand, context: Context) -> str:
        raise AssertionError("a size operand splits the form")


class FixedSizeRenderer(OperandRenderer[FixedSizeOperand]):
    operand_type = FixedSizeOperand

    def choices(self, operand: FixedSizeOperand, context_where: str) -> list[Choice]:
        size = operand.size.get()
        return [Choice(0, size.name, size)]

    def mnemonic(self, operand: FixedSizeOperand, text: str, choice: Choice) -> str:
        return text + "." + choice.name

    def operand(self, operand: FixedSizeOperand, context: Context) -> str:
        raise AssertionError("a fixed size splits the form")


class TableRenderer(OperandRenderer[TableOperand]):
    """A table value in the mnemonic (JNE) or in a /name suffix after the other suffixes (CMPXCHG.Q/ACQUIRE) splits
    the form. A table value in the operand list (FMOVCR's constant ID) is an operand that a line writes as an
    expression.
    """

    operand_type = TableOperand
    splitting = (SyntaxPlace.MNEMONIC, SyntaxPlace.ORDER)

    def choices(self, operand: TableOperand, context_where: str) -> list[Choice] | None:
        if operand.syntax_place is SyntaxPlace.LIST:
            return None
        if operand.syntax_place not in self.splitting:
            raise LoadError(f"{context_where}: the TableGen generator has no place for a {operand.syntax_place} table")
        return [Choice(value, name, aliases=row.names()[1:]) for value, name, row in _rows(operand, context_where)]

    def mnemonic(self, operand: TableOperand, text: str, choice: Choice) -> str:
        if operand.syntax_place is SyntaxPlace.ORDER:
            return text + "/" + choice.name
        if text.count(CONDITION) != 1:
            raise LoadError(f"mnemonic {text} does not show where {operand.name} goes with one {CONDITION}")
        return text.replace(CONDITION, choice.name)

    def operand(self, operand: TableOperand, context: Context) -> str:
        return immediate_operand(operand, context, False, 0)
