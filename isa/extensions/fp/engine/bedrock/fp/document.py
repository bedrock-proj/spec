"""FP's part of the reference document: the IEEE 754 format of each floating-point size and its fields, the FFLAGS
block of an instruction page and the FMOVCR constants."""

from __future__ import annotations

from pathlib import Path

from bedrock.document.instruction import InstructionSection, Mark, flag_block
from bedrock.document.layout import fits
from bedrock.fp.condition import FloatConditionTable
from bedrock.fp.constant import FloatConstantTable
from bedrock.fp.fflags import FFlagEffect, FFlags
from bedrock.fp.float_format import FloatFormat
from bedrock.generator import Fragment
from bedrock.generator.document import Render
from bedrock.generator.latex import escape
from bedrock.instruction import Instruction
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
    """Each size's format and its field widths w and t."""
    return render.template("float_formats.tex.j2", rows=_formats(table))


SPECIAL_VALUES = (
    ("Positive zero", lambda f: f.encoding(0, 0, 0)),
    ("Negative zero", lambda f: f.encoding(1, 0, 0)),
    ("Smallest positive subnormal", lambda f: f.encoding(0, 0, 1)),
    ("Largest positive subnormal", lambda f: f.encoding(0, 0, (1 << f.trailing_significand_bits) - 1)),
    ("Smallest positive normal", lambda f: f.encoding(0, 1, 0)),
    ("One", lambda f: f.encoding(0, f.bias, 0)),
    (
        "Largest positive finite",
        lambda f: f.encoding(0, f.special_exponent - 1, (1 << f.trailing_significand_bits) - 1),
    ),
    ("Positive infinity", lambda f: f.encoding(0, f.special_exponent, 0)),
    ("Negative infinity", lambda f: f.encoding(1, f.special_exponent, 0)),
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
    """The fields S, E and T of each format in a register as wide as the widest size, from the widest down. A field
    name that does not fit its field sits below the row on a leader line.
    """
    found = _formats(table)
    width = found[0][1].bits
    rows = []
    for size, chosen in found:
        fields = [("$S$", "S", 1), ("$E$", "E", chosen.exponent_bits), ("$T$", "T", chosen.trailing_significand_bits)]
        if chosen.bits < width:
            fields.insert(0, ("zero", "zero", width - chosen.bits))
        shown = [(name, bits, not fits(text, bits)) for name, text, bits in fields]
        rows.append((size.name, int(any(callout for _, _, callout in shown)), shown))
    return render.template("float_format_fields.tex.j2", width=width, rows=rows)


def conditions(render: Render, table: FloatConditionTable) -> str:
    """Each floating-point condition: its value, its name, the relations in which it is true and its meaning."""
    rows = [(row, ", ".join(relation.name.lower() for relation in row.relations()) or "none") for row in table.rows]
    return render.template("float_conditions.tex.j2", rows=rows, width=table.width)


def constants(render: Render, table: FloatConstantTable) -> str:
    """Each FMOVCR constant: its ID, its name, its value and the encodings FMOVCR.S and FMOVCR.D write."""
    return render.template("float_constants.tex.j2", table=table)


# The marks of the FFLAGS block. A cause line follows the legend for each + field and a rule line for each * field.
MARKS = {
    FFlagEffect.UNCHANGED: Mark("--", "unchanged"),
    FFlagEffect.ACCRUED: Mark("+", "set to 1 when the cause its line below gives occurs; otherwise unchanged"),
    FFlagEffect.COMPUTED: Mark("*", "writes the value its line below gives"),
}


def fflags(render: Render, instruction: Instruction) -> str | None:
    """The FFLAGS block of an instruction that declares fflags, and the fields it reads besides accruing."""
    declared: FFlags | None = getattr(instruction, "fflags", None)
    if declared is None:
        return None
    parts = [
        flag_block(
            render, "FFLAGS", declared.write, MARKS, FFlagEffect.UNCHANGED, {**declared.causes, **declared.rules}
        )
    ]
    if declared.read is not None:
        read = ", ".join(rf"\texttt{{{escape(name)}}}" for name in declared.read)
        parts.append(rf"\BedrockInstructionField{{FFLAGS Read}}{{{read}}}")
    return "\n".join(parts)


INSTRUCTION_SECTIONS = (InstructionSection(fflags, in_fields=True),)

FRAGMENTS = (
    Fragment(FloatConditionTable, "conditions", conditions),
    Fragment(FloatConstantTable, "constants", constants),
    Fragment(SizeTable, "formats", formats),
    Fragment(SizeTable, "format_fields", format_fields),
    Fragment(SizeTable, "special_values", special_values),
)
