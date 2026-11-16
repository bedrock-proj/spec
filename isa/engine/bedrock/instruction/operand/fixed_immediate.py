from __future__ import annotations

from bedrock.instruction.operand import Operand
from bedrock.instruction.operand.fixed import FixedOperandMixin


class FixedImmediateOperand(Operand, FixedOperandMixin):
    value: int
