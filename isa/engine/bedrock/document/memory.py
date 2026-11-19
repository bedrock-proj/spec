"""The memory model: the atomic memory-order selectors and the instructions that take one."""

from __future__ import annotations

from bedrock.document.instruction import table_users
from bedrock.generator.document import Render
from bedrock.isa import IsaSpec
from bedrock.operand_table.memory_order import MemoryOrderTable


def orders(render: Render, table: MemoryOrderTable) -> str:
    """Each memory-order selector: its code, its name and its ordering effect."""
    return render.template("memory_orders.tex.j2", table=table)


def atomics(render: Render, table: MemoryOrderTable, spec: IsaSpec) -> str:
    """Every instruction of every unit with a memory-order operand, by name."""
    return render.template("instruction_list.tex.j2", instructions=table_users(spec, table))
