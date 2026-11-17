from __future__ import annotations

from bedrock.instruction.syntax import SyntaxPlace
from bedrock.operand_table import OperandTable
from bedrock.value_table.named import TableValue


class ConditionCode(TableValue):
    """One condition. Its predicate over FLAGS is in Sail; aliases are other assembler spellings of its name."""

    aliases: list[str] = []

    def names(self) -> tuple[str, ...]:
        return (self.identity, *self.aliases)


class ConditionCodeTable(OperandTable[ConditionCode]):
    """Manual Table 9-1. The condition name is the mnemonic's suffix (SETcc → SETEQ)."""

    syntax_place = SyntaxPlace.MNEMONIC
