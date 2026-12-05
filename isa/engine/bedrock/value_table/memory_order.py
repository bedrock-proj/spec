"""Memory-ordering value table (`isa/memory_order.yaml`)."""

from __future__ import annotations

from bedrock.value_table import Row, ValueTable


class MemoryOrderTable(ValueTable[Row]):
    """Atomic instruction memory-order selector encodings."""
