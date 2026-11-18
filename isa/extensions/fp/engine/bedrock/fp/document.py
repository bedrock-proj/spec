"""FP's part of the reference document: the IEEE 754 format of each floating-point size and its fields."""

from __future__ import annotations

from pathlib import Path

from bedrock.document.layout import fits
from bedrock.fp.condition import FloatConditionTable
from bedrock.fp.float_format import FloatFormat
from bedrock.generator import Fragment
from bedrock.generator.document import Render
from bedrock.size import Size
from bedrock.size.table import SizeTable

TEMPLATES = Path(__file__).parent / "templates"


def _formats(table: SizeTable) -> list[tuple[Size, FloatFormat]]:
    """The sizes of the table with their formats, widest first. A size is as wide as its format."""
    found = []
    for size in sorted(table.sizes, key=lambda size: size.bytes, reverse=True):
        # FP adds format to Size (extension.py), so the base type does not declare it.
        chosen: FloatFormat = getattr(size, "format")  # noqa: B009
        if chosen.bits != size.bytes * 8:
            raise ValueError(f"{size.path} is {size.bytes * 8} bits, but {chosen} is {chosen.bits}")
        found.append((size, chosen))
    return found


def formats(render: Render, table: SizeTable) -> str:
    """Each size's format, the widths of its fields and its exponent bias."""
    return render.template("float_formats.tex.j2", rows=_formats(table))


SPECIAL_VALUES = (
    ("Positive zero", lambda f: f.encoding(0, 0, 0)),
    ("Negative zero", lambda f: f.encoding(1, 0, 0)),
    ("Smallest positive subnormal", lambda f: f.encoding(0, 0, 1)),
    ("Largest positive subnormal", lambda f: f.encoding(0, 0, (1 << f.fraction_bits) - 1)),
    ("Smallest positive normal", lambda f: f.encoding(0, 1, 0)),
    ("One", lambda f: f.encoding(0, f.bias, 0)),
    ("Largest positive finite", lambda f: f.encoding(0, f.max_exponent - 1, (1 << f.fraction_bits) - 1)),
    ("Positive infinity", lambda f: f.encoding(0, f.max_exponent, 0)),
    ("Negative infinity", lambda f: f.encoding(1, f.max_exponent, 0)),
    ("Default NaN", lambda f: f.default_nan),
)


def special_values(render: Render, table: SizeTable) -> str:
    """The encoding of each named value in each format, narrowest format first."""
    found = list(reversed(_formats(table)))
    rows = [
        (name, [f"0x{value(chosen):0{chosen.bits // 4}X}" for _, chosen in found]) for name, value in SPECIAL_VALUES
    ]
    return render.template("float_special_values.tex.j2", sizes=[size for size, _ in found], rows=rows)


def format_fields(render: Render, table: SizeTable) -> str:
    """The fields of each format in a register as wide as the widest size, from the widest down. A field name that
    does not fit its field sits below the row on a leader line.
    """
    found = _formats(table)
    width = found[0][1].bits
    rows = []
    for size, chosen in found:
        fields = [("s", 1), ("exponent", chosen.exponent_bits), ("fraction", chosen.fraction_bits)]
        if chosen.bits < width:
            fields.insert(0, ("zero", width - chosen.bits))
        shown = [(name, bits, not fits(name, bits)) for name, bits in fields]
        rows.append((size.name, int(any(callout for _, _, callout in shown)), shown))
    return render.template("float_format_fields.tex.j2", width=width, rows=rows)


def conditions(render: Render, table: FloatConditionTable) -> str:
    """Each floating-point condition: its value, its name, the relations in which it is true and its meaning."""
    rows = [(row, ", ".join(relation.name.lower() for relation in row.relations()) or "none") for row in table.rows]
    return render.template("float_conditions.tex.j2", rows=rows, width=table.width)


FRAGMENTS = (
    Fragment(FloatConditionTable, "conditions", conditions),
    Fragment(SizeTable, "formats", formats),
    Fragment(SizeTable, "format_fields", format_fields),
    Fragment(SizeTable, "special_values", special_values),
)
