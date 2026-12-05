"""A CPUID index operand, written as a number."""

from __future__ import annotations

from bedrock.instruction.operand.cpuid_index import CpuidIndexOperand
from bedrock.tablegen.instruction.operand import Context, OperandKind
from bedrock.tablegen.instruction.operand.immediate import immediate_record


class CpuidIndexOperandKind(OperandKind[CpuidIndexOperand]):
    operand_type = CpuidIndexOperand

    def record(self, operand: CpuidIndexOperand, context: Context) -> str:
        return immediate_record(operand, context, operand.value_signed(), 0, context.allowed(operand))
