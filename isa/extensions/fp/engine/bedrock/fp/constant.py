"""FMOVCR's constants: each ID names one fixed value, as a binary32 and a binary64 bit pattern."""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from bedrock.instruction.syntax import SyntaxPlace
from bedrock.operand_table import OperandTable
from bedrock.value_table.named import TableValue


class FloatConstant(TableValue):
    """value is the 8-bit constant ID. description is the constant's value as a formula, in the parameters of a format
    where it depends on the format (MAX, EPSILON). s and d are the bit patterns FMOVCR.S and FMOVCR.D write.
    """

    value: int = Field(ge=0, le=0xFF)
    s: int = Field(ge=0, le=0xFFFF_FFFF)
    d: int = Field(ge=0, le=0xFFFF_FFFF_FFFF_FFFF)


class FloatConstantTable(OperandTable[FloatConstant]):
    """The constants an ID selects; the operand is written as the constant's name in the operand list."""

    syntax_place = SyntaxPlace.LIST

    kind: Literal["float_constant"]
