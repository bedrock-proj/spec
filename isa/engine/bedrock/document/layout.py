"""A layout as the reference shows it: the format diagram, the field table and the tables of named field values."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from bedrock.bits import BitPattern
from bedrock.bits.field import BitField
from bedrock.entity import Entity
from bedrock.generator.document import Render

# Format-diagram metrics (style/bedrock-reference/format-diagram.sty): a bit cell and a 7pt Courier character, in pt.
CELL = 0.087 * 72
CHARACTER = 4.2
# A callout's horizontal stub and the name's inner separation, in bit cells (\BedrockFormatCallout).
STUB = 0.8
SEPARATION = 1 / CELL
# Bit cells across the text width (5.91in, style/bedrock-reference/base.sty); a centered diagram's names may reach
# past the row up to it.
PAGE_BITS = 5.91 / 0.087


def title(name: str) -> str:
    """A name in words as a heading or caption shows it (general-purpose registers: General-Purpose Registers)."""
    return " ".join("-".join(part[:1].upper() + part[1:] for part in word.split("-")) for word in name.split(" "))


@dataclass(frozen=True)
class Caption:
    """How the captions of a layout name its owner: title heads the figure and the tables, and short labels the
    diagram row and comes before join and the field name in a value table's caption.
    """

    title: str
    short: str
    join: str = "."


def named(owner: Entity, kind: str) -> Caption:
    """An owner with a name in words is captioned by that name. An architectural name is followed by its kind
    (PTCR Control Register), and its value tables name the field after it (PTCR.TT).
    """
    if owner.identifier is not None:
        words = title(owner.name)
        return Caption(words, words, " ")
    return Caption(f"{owner.name} {kind}", owner.name)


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


@dataclass(frozen=True)
class Callout:
    """A field too narrow for its name, whose top bit is msb: the name sits depth levels below the row, on side r or l
    of its line.
    """

    msb: int
    field: BitField
    depth: int
    side: str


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


def callouts(parts: list[Span], width: int) -> list[Callout]:
    """Depths and sides for the names that do not fit their fields, so that no name overlaps another name or crosses a
    leader line. A line runs down from the middle of its field to its depth. Names are placed one at a time, each at
    the shallowest depth where it fits, and a name never covers a line not yet placed. Three orders are tried and the
    shallowest result is used: as in the Arm register diagrams, names in the left half on the left of their lines from
    the left end and names in the right half on the right from the right end; every name on the left from the left
    end; every name on the right from the right end.
    """
    lines: list[tuple[float, int, BitField]] = []
    position = 0
    for span in parts:
        if span.field is not None and not fits(span.field.name, span.width):
            lines.append((position + span.width / 2, span.msb, span.field))
        position += span.width
    halves = [(entry, "l") for entry in lines if entry[0] < width / 2]
    halves += [(entry, "r") for entry in reversed(lines) if entry[0] >= width / 2]
    orders = [halves, [(entry, "l") for entry in lines], [(entry, "r") for entry in reversed(lines)]]
    found = [placed for placed in (_place(order, len(lines), width) for order in orders) if placed is not None]
    if lines and not found:
        names = ", ".join(field.name for _, _, field in lines)
        raise ValueError(f"no room below the diagram for the names {names}")
    return min(found, key=lambda placed: max((callout.depth for callout in placed), default=0)) if found else []


def _place(order: list[tuple[tuple[float, int, BitField], str]], count: int, width: int) -> list[Callout] | None:
    margin = (PAGE_BITS - width) / 2
    unplaced = {line for (line, _, _), _ in order}
    placed: list[tuple[float, float, float, int]] = []  # (line x, name left, name right, depth)
    result = []
    for (line, msb, field), side in order:
        unplaced.discard(line)
        size = STUB + SEPARATION * 2 + len(field.name) * CHARACTER / CELL
        left, right = (line - size, line) if side == "l" else (line, line + size)
        if left < -margin or right > width + margin or any(left <= other <= right for other in unplaced):
            return None
        depth = next(
            (
                depth
                for depth in range(1, count + 2)
                if not any(
                    (d == depth and left < other_right and other_left < right)
                    or (d >= depth and left <= x <= right)
                    or (d < depth and other_left <= line <= other_right)
                    for x, other_left, other_right, d in placed
                )
            ),
            None,
        )
        if depth is None:
            return None
        placed.append((line, left, right, depth))
        result.append(Callout(msb, field, depth, side))
    return result


def render_layout(
    render: Render,
    owner: Caption,
    layout: BitPattern,
    fields: dict[str, BitField],
    anchored: bool = True,
    meanings: dict[str, str] | None = None,
) -> str:
    """The diagram of owner's layout, its field table and the value tables its fields name. A layout borrowed from a
    format is anchored where the format is described, so its rows here define no link targets. The meaning of a
    field that an extension adds ends with the name of the extension in parentheses.
    """
    parts = spans(layout, fields)
    named = {callout.msb: callout for callout in callouts(parts, layout.width)}
    shown: list[tuple[str, Span, Callout | None]] = []
    for span in parts:
        if span.field is None:
            shown.append(("reserved" if fits("reserved", span.width) else "", span, None))
        else:
            shown.append((span.field.name, span, named.get(span.msb)))
    tables: list[Any] = [field.values.get() for field in fields.values() if field.values is not None]
    # An extension adds fields only to a layout of its own declaration, and such a layout is drawn anchored.
    added = {
        letter: render.extensions[field.path]
        for letter, field in fields.items()
        if anchored and field.path in render.extensions
    }
    return render.template(
        "layout.tex.j2",
        owner=owner,
        width=layout.width,
        shown=shown,
        meanings=meanings or {},
        drop=max((callout.depth for callout in named.values()), default=0),
        spans=parts,
        tables=tables,
        anchored=anchored,
        extensions=added,
    )
