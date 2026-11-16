from __future__ import annotations

from typing import Literal

from bedrock.instruction.operand import Operand
from bedrock.instruction.operand.constraint import ValueConstraintMixin
from bedrock.instruction.syntax import SyntaxPlace
from bedrock.ref import Ref
from bedrock.size import SizeSet


class SizeOperand(Operand, ValueConstraintMixin):
    """Selects the operation size by the values of a size set."""

    kind: Literal["size"]
    table: Ref[SizeSet]

    @property
    def syntax_place(self) -> SyntaxPlace:
        return SyntaxPlace.SUFFIX
