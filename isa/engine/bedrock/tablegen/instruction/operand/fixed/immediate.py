"""A fixed immediate operand: one value that the instruction always uses."""

from __future__ import annotations

from dataclasses import dataclass

from bedrock.instruction.operand.fixed.immediate import FixedImmediateOperand
from bedrock.tablegen.instruction.operand import Context, OperandKind


@dataclass(frozen=True)
class FixedImmediateOperandRecord:
    name: str
    value: int


class FixedImmediateOperandKind(OperandKind[FixedImmediateOperand]):
    operand_type = FixedImmediateOperand

    def record(self, operand: FixedImmediateOperand, context: Context) -> str:
        value = operand.value
        name = f"FixedImm{'M' if value < 0 else ''}{abs(value)}"
        return context.records.add(FixedImmediateOperandRecord(name, value))
