"""Derived walk `Level` geometry of a page table (D5, D7)."""

from __future__ import annotations

from dataclasses import dataclass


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
