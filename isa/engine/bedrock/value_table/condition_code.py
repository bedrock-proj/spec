"""Condition-code value table with optional mnemonic aliases."""

from __future__ import annotations

from typing import ClassVar

from bedrock.value_table import Row, ValueTable


class ConditionCode(Row):
    """One condition code entry with optional alternate assembler spellings."""

    aliases: tuple[str, ...] = ()

    def names(self) -> tuple[str, ...]:
        return (self.identity, *self.aliases)


class ConditionCodeTable(ValueTable[ConditionCode]):
    """Condition-code mnemonic suffix encodings (`isa/condition_code.yaml`)."""

    syntax_place: ClassVar[str] = "mnemonic"
