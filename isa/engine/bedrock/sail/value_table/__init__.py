"""The enum of a value table: a constructor `<table>_<row>` for each row, with the row's encoding."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from bedrock.sail.declaration.entity import identifier, lowercase
from bedrock.specification import Isa
from bedrock.unit import Unit
from bedrock.value_table import ValueTable


@dataclass(frozen=True)
class TableMember:
    constructor: str
    encoding: int


@dataclass(frozen=True)
class TableEnum:
    name: str
    width: int
    members: tuple[TableMember, ...]


def _table_name(isa: Isa, table: ValueTable[Any]) -> str:
    """The name of `table`, after the name of the declaration that holds it when a declaration other than a unit
    holds it (the field values of a control register, say).
    """
    holder = isa.entity_holder(table)
    return table.identity if holder is None or isinstance(holder, Unit) else f"{holder.identity}_{table.identity}"


def type_name(isa: Isa, table: ValueTable[Any]) -> str:
    """The name of the enum of `table`."""
    return lowercase(_table_name(isa, table))


def table_enums(isa: Isa, unit: Unit) -> tuple[TableEnum, ...]:
    """The enum of each value table that `unit` declares."""
    enums: list[TableEnum] = []
    for table in isa.all(ValueTable):
        if isa.unit_of(table) is not unit:
            continue
        prefix = identifier(_table_name(isa, table).upper())
        enums.append(
            TableEnum(
                name=type_name(isa, table),
                width=table.width,
                members=tuple(
                    TableMember(f"{prefix}_{identifier(row.identity.upper())}", row.value) for row in table.rows
                ),
            )
        )
    return tuple(enums)
