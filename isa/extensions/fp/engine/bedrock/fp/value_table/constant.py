"""`FloatConstantTable` for `FMOVCR` floating-point constant encodings (D5)."""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from bedrock.value_table import Row, ValueTable


class FloatConstantRow(Row):
    """One named constant in `FMOVCR`'s `CONSTANT` table with binary32 (`s`) and binary64 (`d`) bit patterns."""

    s: int = Field(ge=0, lt=1 << 32)
    d: int = Field(ge=0, lt=1 << 64)


class FloatConstantTable(ValueTable[FloatConstantRow]):
    """Operand table mapping `FMOVCR` selector encodings to exact binary32/binary64 bit encodings."""

    kind: Literal["float_constant"] = "float_constant"
