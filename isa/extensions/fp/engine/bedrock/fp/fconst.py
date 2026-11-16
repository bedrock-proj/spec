"""The FMOVCR constant-ID table: named binary64 constants selected by an unsigned 16-bit ID."""

from __future__ import annotations

from bedrock.instruction.syntax import SyntaxPlace
from bedrock.operand_table import OperandTable
from bedrock.value_table import TableValue


class FconstTable(OperandTable[TableValue]):
    syntax_place = SyntaxPlace.LIST
