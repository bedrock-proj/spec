from __future__ import annotations

from typing import ClassVar, Literal

from bedrock.errors import LoadError
from bedrock.instruction.operand import Operand
from bedrock.instruction.operand.place import Place
from bedrock.instruction.syntax import SyntaxPlace
from bedrock.size.set import SizeSet
from bedrock.table_values import TableValuesMixin


class SizeOperand(TableValuesMixin[SizeSet], Operand):
    """Selects the operation size by the values of a size set."""

    places: ClassVar = frozenset({Place.FIELD})
    sets_size: ClassVar[bool] = True

    kind: Literal["size"]

    @property
    def syntax_place(self) -> SyntaxPlace:
        return SyntaxPlace.SUFFIX

    def named_width(self, size: int | None, where: str) -> int | str:
        if size is None:
            raise LoadError(f"{where}: {self.name} gives the operation size, which has no value here")
        return size

    def summary(self, where: str = "") -> str:
        names = self.allowed_names(where)
        return "Operation size: " + (", ".join(names[:-1]) + " or " + names[-1] if len(names) > 1 else names[0])
