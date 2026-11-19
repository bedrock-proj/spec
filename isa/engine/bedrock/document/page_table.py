"""Page tables: the paging formats and their linear addresses, the levels, the walk of each format and the
descriptors.
"""

from __future__ import annotations

from dataclasses import dataclass

from bedrock.document.layout import named, render_layout
from bedrock.generator.document import Render
from bedrock.page_table import Level, LevelFieldKind, PageTable, PagingFormat

UNITS = ("bytes", "KiB", "MiB", "GiB", "TiB", "PiB", "EiB")


def size(count: int) -> str:
    """A power-of-two byte count in the largest binary unit that keeps it whole."""
    unit = 0
    while count >= 1024 and count % 1024 == 0 and unit + 1 < len(UNITS):
        count //= 1024
        unit += 1
    return f"{count} {UNITS[unit]}"


@dataclass(frozen=True)
class Part:
    """A field of a format's linear address: its name, its path and bits msb..lsb."""

    name: str
    path: str
    msb: int
    lsb: int

    @property
    def width(self) -> int:
        return self.msb - self.lsb + 1

    @property
    def bits(self) -> str:
        return f"{self.msb}..{self.lsb}"


def parts(table: PageTable, paging: PagingFormat) -> list[Part]:
    """The linear address of a format from bit 63: the sign field takes every bit above the root index."""
    assert table.layout is not None
    sign = table.sign_bit(paging)
    found = []
    for letter, field in table.fields.labelled():
        run = table.layout.run(letter)
        if field.kind is LevelFieldKind.SIGN:
            found.append(Part(field.name, field.path, run.msb, sign + 1))
        elif run.msb <= sign:
            found.append(Part(field.name, field.path, run.msb, run.lsb))
    return sorted(found, key=lambda part: -part.msb)


def formats(render: Render, table: PageTable) -> str:
    """Each format's PTCR.TT value, root level and canonical bits, and the figure of every format's linear address."""
    rows = [(paging, table.sign_bit(paging), parts(table, paging)) for paging in table.formats]
    return render.template("page_table_formats.tex.j2", table=table, rows=rows)


def levels(render: Render, table: PageTable) -> str:
    """Each level of the deepest format: its index bits, its table object and the leaf that ends a walk there."""
    deepest = max(table.formats, key=lambda paging: len(table.levels(paging)))
    paths = {field.name: field.path for field in table.fields}
    rows = [(level, paths[level.name], _index_bits(level)) for level in table.levels(deepest)]
    return render.template("page_table_levels.tex.j2", rows=rows, size=size)


def walks(render: Render, table: PageTable) -> str:
    """The walk figure of each format, from the root to the physical address of an L1 leaf."""
    shown = [(paging, [(level, _index_bits(level)) for level in table.levels(paging)]) for paging in table.formats]
    return render.template("page_table_walks.tex.j2", walks=shown, size=size)


def descriptors(render: Render, table: PageTable) -> str:
    """The diagram, the field table and the value tables of each descriptor layout."""
    found = []
    for descriptor in table.descriptors:
        assert descriptor.layout is not None
        found.append(
            (
                descriptor,
                render_layout(
                    render, named(descriptor, "Descriptor"), descriptor.layout, dict(descriptor.fields.labelled())
                ),
            )
        )
    return render.template("page_table_descriptors.tex.j2", layouts=found)


def _index_bits(level: Level) -> str:
    return f"{level.leaf_offset_bits + level.index_bits - 1}..{level.leaf_offset_bits}"
