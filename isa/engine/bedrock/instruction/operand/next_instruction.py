from __future__ import annotations

from collections.abc import Sequence
from typing import ClassVar, Literal

from bedrock.instruction.operand import Operand
from bedrock.instruction.operand.place import Place
from bedrock.statement.line import Hole
from bedrock.statement.spelled import Spelled, Writing
from bedrock.statement.value import Statements


class NextInstructionOperand(Operand):
    """The instruction that follows, written as an operand: REPcc Rn(r), (<instruction>)."""

    places: ClassVar = frozenset({Place.FIXED})

    kind: Literal["next_instruction"]

    def notation(self, bits: int | None) -> str:
        return "<instruction>"

    def spelled(self, writing: Writing) -> Sequence[Spelled]:
        """An instruction statement in parentheses, as one place."""
        return [Spelled((Hole(Statements(), (self.name,)),))]

    def summary(self) -> str:
        return "The instruction that follows, repeated"
