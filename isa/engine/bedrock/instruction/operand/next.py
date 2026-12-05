"""Next-instruction pseudo-operand for repeat prefix instructions (`REPcc`)."""

from __future__ import annotations

from typing import Literal

from bedrock.instruction.operand import Operand, Place


class NextInstructionOperand(Operand):
    """Fixed operand referencing the instruction immediately following a repeat prefix."""

    kind: Literal["next_instruction"] = "next_instruction"
    place: Place = Place.FIXED

    def notation(self, bits: int | None) -> str:
        return "<instruction>"
