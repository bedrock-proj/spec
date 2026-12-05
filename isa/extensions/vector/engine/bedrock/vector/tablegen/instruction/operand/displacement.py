"""A gather or scatter displacement: a number as wide as an address."""

from __future__ import annotations

from bedrock.tablegen.instruction.operand import Context, OperandKind
from bedrock.tablegen.instruction.operand.immediate import immediate_record
from bedrock.vector.instruction.operand.displacement import DisplacementOperand


class DisplacementOperandKind(OperandKind[DisplacementOperand]):
    operand_type = DisplacementOperand

    def record(self, operand: DisplacementOperand, context: Context) -> str:
        return immediate_record(
            operand, context, operand.value_signed(), context.address_bits, context.allowed(operand)
        )
