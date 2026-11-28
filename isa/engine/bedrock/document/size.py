"""Sizes: every unit's size names and the bytes of each, and where each size lies in a register of the widest size."""

from __future__ import annotations

from bedrock.generator.document import Render
from bedrock.isa import IsaSpec
from bedrock.size.kind import SIZE
from bedrock.size.table import SizeTable


def sizes(render: Render, table: SizeTable, spec: IsaSpec) -> str:
    """Each size of every unit, in unit order. The Extension column names the extension that declares a size, and
    None for a size of the base.
    """
    tables = [(unit, unit.content(SIZE)) for unit in spec.units]
    rows = [
        (size, "None" if unit is spec.base else unit.name)
        for unit, declared in tables
        if declared is not None
        for size in declared.sizes
    ]
    return render.template("sizes.tex.j2", rows=rows)


def subfields(render: Render, table: SizeTable) -> str:
    """Each size of the table as the low bits of a value of its widest size, from the widest down; the bits above it
    are the extension that a write of the size defines.
    """
    ordered = sorted(table.sizes, key=lambda size: size.bytes, reverse=True)
    width = ordered[0].bytes * 8
    rows = [(size.name, width - size.bytes * 8, size.bytes * 8) for size in ordered]
    return render.template("size_subfields.tex.j2", width=width, rows=rows)


def integer_ranges(render: Render, table: SizeTable) -> str:
    """The values each size of the table holds as an unsigned and as a signed integer."""
    rows = [
        (size, (1 << size.bytes * 8) - 1, -(1 << size.bytes * 8 - 1), (1 << size.bytes * 8 - 1) - 1)
        for size in table.sizes
    ]
    return render.template("integer_ranges.tex.j2", rows=rows)


def integer_formats(render: Render, table: SizeTable) -> str:
    """Each size of the table as an unsigned integer, then as a signed integer with its sign bit."""
    return render.template("integer_formats.tex.j2", sizes=list(table.sizes))
