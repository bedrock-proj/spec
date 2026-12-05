"""Encoded operation-size table operand."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Literal

from bedrock.declaration.reference import Ref
from bedrock.instruction.operand import Lookup, Operand
from bedrock.register.width import WidthRule
from bedrock.size import Size, SizeSet


class SizeOperand(Lookup, Operand):
    """Operand selecting a data operation `Size` from a `SizeSet`."""

    kind: Literal["size"] = "size"
    table: Ref[SizeSet]

    def operand_width(self, size_bits: int | None) -> int | WidthRule | None:
        return size_bits

    def _table_values_and_width(self) -> tuple[Mapping[str, int], int]:
        return self.table.target.values, self.table.target.width

    def allowed_sizes(self, encoding_bits: int | None = None, where: str = "") -> tuple[Size, ...]:
        """Return allowed `Size` objects in declared `SizeSet` order."""
        allowed_encodings = self.resolve_values(
            self.table.target.values,
            self.table.target.width,
            encoding_bits=encoding_bits,
            where=where or self.name,
        )
        return tuple(
            row.size.target
            for row in self.table.target.rows
            if allowed_encodings is None or row.value in allowed_encodings
        )
