"""Named `ValueTable` encoding operand."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Literal

from bedrock.declaration.reference import Ref
from bedrock.instruction.operand import Lookup, Operand
from bedrock.value_table import Row, ValueTable


class TableOperand(Lookup, Operand):
    """Operand encoded or passed as a member of a named `ValueTable`."""

    kind: Literal["table"] = "table"
    table: Ref[ValueTable[Row]]

    @property
    def syntax_place(self) -> str:
        """Where this operand appears in assembly syntax according to its `ValueTable`."""
        return self.table.target.syntax_place

    def _table_values_and_width(self) -> tuple[Mapping[str, int], int]:
        return self.table.target.values, self.table.target.width
