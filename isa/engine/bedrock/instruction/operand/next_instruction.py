from __future__ import annotations

from typing import Literal

from bedrock.instruction.operand import Operand
from bedrock.instruction.operand.fixed import FixedOperandMixin


class NextInstructionOperand(Operand, FixedOperandMixin):
    """The instruction that follows, written as an operand: REPcc Rn(r), (<instruction>)."""

    kind: Literal["next_instruction"]
