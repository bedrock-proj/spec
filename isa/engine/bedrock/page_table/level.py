"""Derived walk `Level` geometry and `PageTableLevelTable` value table (D5, D7)."""

from __future__ import annotations

from dataclasses import dataclass

from bedrock.declaration.reference import Ref
from bedrock.page_table.field.index import IndexField
from bedrock.value_table import Row, ValueTable


@dataclass(frozen=True)
class Level:
    """Resolved geometry of one page-table walk level."""

    name: str
    index_bits: int
    leaf_offset_bits: int
    descriptor_bytes: int

    @property
    def entries(self) -> int:
        return 1 << self.index_bits

    @property
    def table_bytes(self) -> int:
        return self.entries * self.descriptor_bytes

    @property
    def leaf_bytes(self) -> int:
        return 1 << self.leaf_offset_bits


class PageTableLevelRow(Row):
    """Value table row linking an encoding value to a page-table `IndexField` level."""

    level: Ref[IndexField]


class PageTableLevelTable(ValueTable[PageTableLevelRow]):
    """Value table whose rows reference `PageTable` walk `IndexField`s (D5)."""
