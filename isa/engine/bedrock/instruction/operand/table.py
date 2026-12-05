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

    def allowed_names(self, encoding_bits: int | None = None, where: str = "") -> tuple[str, ...]:
        """Return allowed entry spellings (including row aliases) in declared row order."""
        table = self.table.target
        allowed = self.resolve_values(
            table.values,
            table.width,
            encoding_bits=encoding_bits,
            where=where or self.name,
        )
        return tuple(name for row in table.rows if allowed is None or row.value in allowed for name in row.names())
