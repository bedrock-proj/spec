"""A control register operand, written as its selector number."""

from __future__ import annotations

from bedrock.instruction.operand.control_register import ControlRegisterOperand
from bedrock.tablegen.instruction.operand import Context, OperandKind
from bedrock.tablegen.instruction.operand.immediate import immediate_record


class ControlRegisterOperandKind(OperandKind[ControlRegisterOperand]):
    operand_type = ControlRegisterOperand

    def record(self, operand: ControlRegisterOperand, context: Context) -> str:
        return immediate_record(operand, context, operand.value_signed(), 0, context.allowed(operand))
