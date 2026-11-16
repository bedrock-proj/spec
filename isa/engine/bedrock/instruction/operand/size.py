from __future__ import annotations

from typing import ClassVar, Literal

from bedrock.instruction.operand import Operand
from bedrock.instruction.operand.mixin.table_values import TableValuesMixin
from bedrock.instruction.operand.place import Place
from bedrock.instruction.syntax import SyntaxPlace
from bedrock.size.set import SizeSet


class SizeOperand(TableValuesMixin[SizeSet], Operand):
    """Selects the operation size by the values of a size set."""

    places: ClassVar = frozenset({Place.FIELD})
    sets_size: ClassVar[bool] = True

    kind: Literal["size"]

    @property
    def syntax_place(self) -> SyntaxPlace:
        return SyntaxPlace.SUFFIX
