"""Page tables: the paging formats and their linear addresses, the levels, the walk of each format and the
descriptors.
"""

from __future__ import annotations

from dataclasses import dataclass

from bedrock.document.layout import named, render_layout
from bedrock.generator.document import Render
from bedrock.page_table import Descriptor, Level, LevelFieldKind, PageTable, PagingFormat

UNITS = ("bytes", "KiB", "MiB", "GiB", "TiB", "PiB", "EiB")


def size(count: int) -> str:
    """A power-of-two byte count in the largest binary unit that keeps it whole."""
    unit = 0
    while count >= 1024 and count % 1024 == 0 and unit + 1 < len(UNITS):
        count //= 1024
        unit += 1
    return f"{count} {UNITS[unit]}"


def parts(table: PageTable, paging: PagingFormat) -> list[Cell]:
    """The linear address of a format from bit 63: the sign field takes every bit above the root index."""
    assert table.layout is not None
    sign = table.sign_bit(paging)
    found = []
    for letter, field in table.fields.labelled():
        run = table.layout.run(letter)
        if field.kind is LevelFieldKind.SIGN:
            found.append(Cell(field.name, run.msb, sign + 1))
        elif run.msb <= sign:
            found.append(Cell(field.name, run.msb, run.lsb))
    return sorted(found, key=lambda part: -part.msb)


def formats(render: Render, table: PageTable) -> str:
    """Each format's PTCR.TT value, root level and canonical bits."""
    rows = [(paging, table.sign_bit(paging)) for paging in table.formats]
    return render.template("page_table_formats.tex.j2", table=table, rows=rows)


def levels(render: Render, table: PageTable) -> str:
    """Each level of the deepest format: its index bits, its table object and the leaf that ends a walk there."""
    deepest = max(table.formats, key=lambda paging: len(table.levels(paging)))
    paths = {field.name: field.path for field in table.fields}
    rows = [(level, paths[level.name], _index_bits(level)) for level in table.levels(deepest)]
    return render.template("page_table_levels.tex.j2", rows=rows, size=size)


@dataclass(frozen=True)
class WalkGeometry:
    """Where the walk figure puts its parts, in inches: a 64-bit address bar is 64 * bit wide, from x = 0."""

    bit: float = 0.08
    bar_height: float = 0.22
    table_x: float = 0.95
    table_width: float = 1.20
    entry_x: float = 2.70
    entry_width: float = 0.90
    canonical_y: float = -0.50
    root_y: float = -1.00
    first_row_y: float = -1.50
    row_pitch: float = 0.65
    physical_drop: float = 0.80
    lane_x: float = 3.30
    lane_pitch: float = 0.15
    bend_y: float = -0.12
    bend_pitch: float = 0.08


GEOMETRY = WalkGeometry()


@dataclass(frozen=True)
class Cell:
    """A field of an address bar in the walk figure, bits msb..lsb."""

    name: str
    msb: int
    lsb: int

    @property
    def left(self) -> float:
        return (63 - self.msb) * GEOMETRY.bit

    @property
    def right(self) -> float:
        return (64 - self.lsb) * GEOMETRY.bit

    @property
    def center(self) -> float:
        return (self.left + self.right) / 2


@dataclass(frozen=True)
class Step:
    """A level of the walk figure: its row, and the dashed line from its index field to its descriptor. The line runs
    down at x = lane; when the lane is outside the field, it leaves the field at x = source and turns at y = bend.
    """

    level: Level
    y: float
    lane: float
    source: float
    bend: float | None


@dataclass(frozen=True)
class Walk:
    """The walk of a format at its greatest depth: the linear address, a step per level and the physical address of an
    L1 leaf. root links the control register field that gives the root table object. leaf and pointer are the
    descriptor layouts that end and continue the walk; frame and next_table name their fields that give the physical
    frame and the next table object.
    """

    paging: PagingFormat
    linear: list[Cell]
    steps: list[Step]
    physical: list[Cell]
    root: str
    leaf: Descriptor
    pointer: Descriptor
    frame: str
    next_table: str

    @property
    def sign(self) -> Cell:
        return self.linear[0]

    @property
    def offset(self) -> Cell:
        return self.linear[-1]

    @property
    def physical_y(self) -> float:
        return self.steps[-1].y - GEOMETRY.physical_drop

    @property
    def height(self) -> float:
        return 0.9 - self.physical_y


def walk(render: Render, table: PageTable, paging: PagingFormat) -> Walk:
    """Lay out the walk figure of a format. A lower level's line runs further right and turns higher, so no two lines
    cross.
    """
    linear = parts(table, paging)
    cells = {cell.name: cell for cell in linear}
    levels = table.levels(paging)
    steps = []
    for index, level in enumerate(levels):
        cell = cells[level.name]
        lane = GEOMETRY.lane_x + GEOMETRY.lane_pitch * index
        inside = cell.left <= lane <= cell.right
        bend = None if inside else GEOMETRY.bend_y - GEOMETRY.bend_pitch * (len(levels) - 1 - index)
        assert inside or cell.center < lane, f"{paging.name}: the line of {level.name} runs left"
        steps.append(Step(level, GEOMETRY.first_row_y - GEOMETRY.row_pitch * index, lane, cell.center, bend))
    assert linear[-1].center > steps[-1].lane, f"{paging.name}: the offset line crosses an index line"
    leaf, pointer = table.leaf(), table.table_pointer()
    frame, next_table = leaf.frame.get(), pointer.next_table.get()
    run = leaf.run(frame)
    physical = [Cell(frame.name, run.msb, run.lsb), Cell(linear[-1].name, levels[-1].leaf_offset_bits - 1, 0)]
    root = render.reference(table.root.path, None, f"{table.path} walk")
    return Walk(paging, linear, steps, physical, root, leaf, pointer, frame.name, next_table.name)


def walks(render: Render, table: PageTable) -> str:
    """The walk figure of each format, from the root to the physical address of an L1 leaf."""
    shown = [walk(render, table, paging) for paging in table.formats]
    return render.template("page_table_walks.tex.j2", walks=shown, size=size, g=GEOMETRY)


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
