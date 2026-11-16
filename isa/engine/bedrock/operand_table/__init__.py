"""Value tables that instruction operands select from. Each table type says where its operand appears in syntax."""

from __future__ import annotations

from typing import ClassVar

from bedrock.instruction.syntax import SyntaxPlace
from bedrock.value_table import ValueTable
from bedrock.value_table.named import TableValue


class OperandTable[V: TableValue](ValueTable[V]):
    syntax_place: ClassVar[SyntaxPlace]
