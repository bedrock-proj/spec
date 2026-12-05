"""A value table operand that the operand list writes as a number."""

from __future__ import annotations

from bedrock.declaration.error import LoadError
from bedrock.instruction.operand.table import TableOperand
from bedrock.instruction.syntax import SyntaxPlace
from bedrock.tablegen.instruction.operand import Context, OperandKind
from bedrock.tablegen.instruction.operand.immediate import immediate_record


class TableOperandKind(OperandKind[TableOperand]):
    operand_type = TableOperand

    def record(self, operand: TableOperand, context: Context) -> str:
        if operand.syntax_place != SyntaxPlace.LIST:
            raise LoadError(f"{context.where}: the mnemonic spells {operand.name}, so the operand list cannot")
        allowed = context.allowed(operand)
        if allowed is None:
            values = frozenset(operand.table.target.values.values())
            if len(values) < 1 << context.bits(operand):
                allowed = values
        return immediate_record(operand, context, False, 0, allowed)
