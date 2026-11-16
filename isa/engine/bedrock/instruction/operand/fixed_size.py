from __future__ import annotations

from bedrock.instruction.operand import Operand
from bedrock.instruction.operand.fixed import FixedOperandMixin
from bedrock.instruction.syntax import SyntaxPlace
from bedrock.ref import Ref
from bedrock.size import Size


class FixedSizeOperand(Operand, FixedOperandMixin):
    """The operation size of a form that has no size selector field (the .Q of ADD.Q 8, SP)."""

    size: Ref[Size]

    @property
    def syntax_place(self) -> SyntaxPlace:
        return SyntaxPlace.SUFFIX
