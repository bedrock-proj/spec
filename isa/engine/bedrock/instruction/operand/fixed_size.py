from __future__ import annotations

from typing import ClassVar, Literal

from bedrock.instruction.operand import Operand
from bedrock.instruction.operand.place import Place
from bedrock.instruction.syntax import SyntaxPlace
from bedrock.ref import Ref
from bedrock.size import Size


class FixedSizeOperand(Operand):
    """The operation size of a form that has no size selector field (the .Q of ADD.Q 8, SP)."""

    places: ClassVar = frozenset({Place.FIXED})
    sets_size: ClassVar[bool] = True

    kind: Literal["size"]
    size: Ref[Size]

    @property
    def syntax_place(self) -> SyntaxPlace:
        return SyntaxPlace.SUFFIX

    def named_width(self, size: int | None, where: str) -> int | str:
        return self.size.get().bytes * 8

    def summary(self) -> str:
        return f"Operation size: {self.size.get().name}"
