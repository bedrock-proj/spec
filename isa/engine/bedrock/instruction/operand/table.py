from __future__ import annotations

from typing import Any, ClassVar, Literal

from bedrock.instruction.operand import Operand
from bedrock.instruction.operand.place import Place
from bedrock.instruction.syntax import SyntaxPlace
from bedrock.operand_table import OperandTable
from bedrock.table_values import TableValuesMixin


class TableOperand(TableValuesMixin[OperandTable[Any]], Operand):
    """Selects a row of an operand table (condition, memory order). The table type places it in syntax."""

    places: ClassVar = frozenset({Place.FIELD, Place.PAYLOAD})

    kind: Literal["table"]

    @property
    def syntax_place(self) -> SyntaxPlace:
        return self.table.get().syntax_place

    def value_signed(self) -> bool:
        return False

    def summary(self) -> str:
        return self.table.get().name.replace("_", " ").capitalize()
