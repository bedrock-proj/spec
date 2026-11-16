from __future__ import annotations

from typing import ClassVar, Literal

from bedrock.instruction.operand import Operand
from bedrock.instruction.operand.place import Place


class NextInstructionOperand(Operand):
    """The instruction that follows, written as an operand: REPcc Rn(r), (<instruction>)."""

    places: ClassVar = frozenset({Place.IMPLICIT})

    kind: Literal["next_instruction"]
