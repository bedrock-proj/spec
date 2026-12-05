"""A register pair operand: a pair of the group that its field selects."""

from __future__ import annotations

from bedrock.instruction.operand.register.pair import RegisterPairOperand
from bedrock.tablegen.instruction.operand import Context, OperandKind
from bedrock.tablegen.instruction.operand.register import register_record
from bedrock.tablegen.register.group import pair_class


class RegisterPairOperandKind(OperandKind[RegisterPairOperand]):
    operand_type = RegisterPairOperand

    def record(self, operand: RegisterPairOperand, context: Context) -> str:
        return register_record(context, pair_class(operand.group.target))
