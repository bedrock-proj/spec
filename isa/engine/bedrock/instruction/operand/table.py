from __future__ import annotations

from typing import Literal

from pydantic import Field

from bedrock.instruction.operand import Operand
from bedrock.instruction.operand.constraint import ValueConstraintMixin
from bedrock.instruction.syntax import SyntaxPlace
from bedrock.operand_table import OperandTable
from bedrock.ref import Ref


class TableOperand(Operand, ValueConstraintMixin):
    """Selects a row of an operand table (condition, memory order, counter ID). The table type places it in syntax.

    In an encoding field its width is the field's; a payload states bits.
    """

    kind: Literal["table"]
    table: Ref[OperandTable]  # type: ignore[type-arg]
    bits: int | None = Field(default=None, gt=0)

    @property
    def syntax_place(self) -> SyntaxPlace:
        return self.table.get().syntax_place
