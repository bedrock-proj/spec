from __future__ import annotations

from bedrock.instruction.syntax import SyntaxPlace
from bedrock.operand_table import OperandTable
from bedrock.value_table.named import TableValue


class MemoryOrderTable(OperandTable[TableValue]):
    """Manual Table 10-2. The selector follows the mnemonic as /order."""

    syntax_place = SyntaxPlace.ORDER
