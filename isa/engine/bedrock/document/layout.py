"""A layout as the reference shows it: the format diagram, the field table and the tables of named field values."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from bedrock.bit_field import BitField
from bedrock.bits import BitPattern
from bedrock.generator.document import Render

# Format-diagram metrics (style/bedrock-reference/format-diagram.sty): a bit cell and a 7pt Courier character, in pt.
CELL = 0.087 * 72
CHARACTER = 4.2


@dataclass(frozen=True)
class Span:
    """Bits msb..lsb of a layout: a field, or reserved bits when field is None."""

    msb: int
    lsb: int
    field: BitField | None
    letter: str

    @property
    def width(self) -> int:
        return self.msb - self.lsb + 1

    @property
    def bits(self) -> str:
        return str(self.msb) if self.msb == self.lsb else f"{self.msb}..{self.lsb}"


def spans(layout: BitPattern, fields: dict[str, BitField]) -> list[Span]:
    """The layout from its top bit: each field run and each run of reserved bits."""
    result: list[Span] = []
    position = layout.width - 1
    runs = {run.msb: run for run in layout.runs}
    while position >= 0:
        run = runs.get(position)
        if run is not None:
            result.append(Span(run.msb, run.lsb, fields[run.letter], run.letter))
            position = run.lsb - 1
            continue
        low = position
        while low - 1 >= 0 and (low - 1) not in {bit for r in layout.runs for bit in range(r.lsb, r.msb + 1)}:
            low -= 1
        result.append(Span(position, low, None, "_"))
        position = low - 1
    return result


def fits(text: str, bits: int, cell: float = CELL) -> bool:
    return len(text) * CHARACTER + 1 <= bits * cell


def render_layout(
    render: Render, owner: str, layout: BitPattern, fields: dict[str, BitField], anchored: bool = True
) -> str:
    """The diagram of owner's layout, its field table and the value tables its fields name. A layout borrowed from a
    format is anchored where the format is described, so its rows here define no link targets.
    """
    parts = spans(layout, fields)
    shown = []
    abbreviations = []
    for span in parts:
        if span.field is None:
            shown.append(("reserved" if fits("reserved", span.width) else "", span))
        elif fits(span.field.name, span.width):
            shown.append((span.field.name, span))
        else:
            shown.append((span.letter, span))
            abbreviations.append((span.letter, span.field.name))
    tables: list[Any] = [field.values.get() for field in fields.values() if field.values is not None]
    return render.template(
        "layout.tex.j2",
        owner=owner,
        width=layout.width,
        shown=shown,
        abbreviations=abbreviations,
        spans=parts,
        tables=tables,
        anchored=anchored,
    )
