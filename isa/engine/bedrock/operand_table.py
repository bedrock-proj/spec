"""Value tables that instruction operands select from. A unit's engine code names the table files it reads.

Each table type says where its operand appears in assembly syntax.
"""

from __future__ import annotations

from typing import Any, ClassVar

from bedrock.collection import Collection
from bedrock.instruction.syntax import SyntaxPlace
from bedrock.key.name import Name
from bedrock.loader.context import LoadContext
from bedrock.loader.kind import Kind
from bedrock.unit import Unit
from bedrock.value_table import TableValue, ValueTable


class OperandTable[V: TableValue](ValueTable[V]):
    syntax_place: ClassVar[SyntaxPlace]


class ConditionCode(TableValue):
    """One condition. Its predicate over FLAGS is in Sail; aliases are other assembler spellings of its name."""

    aliases: list[str] = []

    @property
    def names(self) -> tuple[str, ...]:
        return (self.name, *self.aliases)


class ConditionCodeTable(OperandTable[ConditionCode]):
    """Manual Table 9-1. The condition name is the mnemonic's suffix (SETcc → SETEQ)."""

    syntax_place = SyntaxPlace.MNEMONIC


class MemoryOrderTable(OperandTable[TableValue]):
    """Manual Table 10-2. The selector follows the mnemonic as /order."""

    syntax_place = SyntaxPlace.ORDER


class CounterTable(OperandTable[TableValue]):
    """Manual Table 18-2: the standard RDPMC counter IDs."""

    syntax_place = SyntaxPlace.LIST


# The operand tables the base reads: <file>.yaml in the unit directory, path <unit path>/<file>.
BASE_TABLES: dict[str, type[OperandTable[Any]]] = {
    "condition_code": ConditionCodeTable,
    "memory_order": MemoryOrderTable,
    "pmc_counter": CounterTable,
}


class OperandTableKind(Kind[Unit]):
    slot = "operand_tables"

    def load(self, context: LoadContext, unit: Unit) -> Collection[Name, OperandTable[Any]] | None:
        tables: list[tuple[str, OperandTable[Any]]] = []
        for file, model in unit.value_tables.items():
            relative = f"{unit.root}/{file}.yaml"
            if not context.exists(relative):
                continue
            table = context.validate(model, context.read(relative), relative)
            table.register(context, f"{unit.path}/{file}")
            tables.append((file, table))
        if not tables:
            return None
        return Collection(tuple(table for _, table in tables), tuple(file for file, _ in tables))

    def check(self, context: LoadContext, unit: Unit, tables: Collection[Name, OperandTable[Any]]) -> None:
        for table in tables:
            table.check()


KIND = OperandTableKind()
