"""Instruction encoding: the encoded length that byte 0 selects, the opcode spaces and representative encodings
(manual chapter 5).
"""

from __future__ import annotations

from bedrock.document.bit_diagram import Segment, diagram_bytes
from bedrock.document.instruction import every_instruction, form_view
from bedrock.ea.form.compact import CompactForm
from bedrock.ea.form.compact.escape import EscapeForm
from bedrock.generator.document import Render
from bedrock.instruction import Instruction
from bedrock.isa import IsaSpec
from bedrock.opcode_space import OpcodeSpace
from bedrock.opcode_space.table import OpcodeSpaceTable

# The bits of byte 0 that select the framing and the encoded length (manual 5.2).
HEADER_BITS = 6


def lengths(render: Render, table: OpcodeSpaceTable) -> str:
    """Each value of bits 7..2 of byte 0 and the encoded length it selects (manual Table 5-1)."""
    rows: list[tuple[str, str]] = []
    for space in _framings(table):
        framing = space.framing.text
        if not table.extended(space):
            rows.append((framing + "x" * (HEADER_BITS - len(framing)), str(space.bytes)))
            continue
        width = space.framing.run(table.length.field).width
        prefix = framing.replace(table.length.field, "")
        for value in range(1 << width):
            length = "invalid" if value in table.length.invalid else str(table.length.base + value)
            rows.append((prefix + format(value, f"0{width}b"), length))
    return render.template("encoding_lengths.tex.j2", rows=rows)


def _framings(table: OpcodeSpaceTable) -> list[OpcodeSpace]:
    """The first opcode space of each framing, in table order."""
    first: dict[str, OpcodeSpace] = {}
    for space in table.spaces:
        first.setdefault(space.framing.text, space)
    return list(first.values())


def headers(render: Render, table: OpcodeSpaceTable) -> str:
    """Each framing's header: its fixed bits, the length field L, the class field C and the bits E of the opcode
    space that its forms define, up to the end of the byte that holds the last framing or class bit.
    """
    rows: list[tuple[str, list[list[Segment]]]] = []
    for space in _framings(table):
        bits = space.framing.text + ("C" * table.class_bits if space.classes is not None else "")
        bits += "E" * (-len(bits) % 8)
        name = "extended" if table.extended(space) else space.name.lower()
        rows.append((name, diagram_bytes(bits, [])))
    return render.template("encoding_headers.tex.j2", rows=rows)


def record(render: Render, table: OpcodeSpaceTable, spec: IsaSpec) -> str:
    """The parts of an instruction record and the byte counts each can have (manual 5.1, 5.4)."""
    descriptors = {
        size for entity in render.entities if isinstance(entity, EscapeForm) for size in entity.escape_lengths()
    }
    payloads = {
        variant.payload.bits // 8
        for entity in render.entities
        if isinstance(entity, CompactForm)
        for variant in entity.variants
        if variant.payload is not None
    }
    payloads |= {
        bits // 8
        for instruction in every_instruction(spec)
        for form in instruction.forms
        for variant in form.variants
        for bits in variant.bits.values()
    }
    sizes = [space.bytes for space in table.spaces]
    shortest = min(space.bytes for space in table.spaces if table.extended(space))
    rows = [
        ("Opcode space", f"{min(sizes)} through {max(sizes)}"),
        ("Extended EA descriptor", _either(descriptors)),
        ("Other payload", _either(payloads)),
        ("Padding", f"0 through {table.max_length - shortest}"),
    ]
    return render.template("encoding_record.tex.j2", rows=rows)


def _either(values: set[int]) -> str:
    ordered = [str(value) for value in sorted(values)]
    return ordered[0] if len(ordered) == 1 else ", ".join(ordered[:-1]) + " or " + ordered[-1]


def spaces(render: Render, table: OpcodeSpaceTable) -> str:
    """Each opcode space: the framing and class values that select it, its own bytes and the lengths it allows
    (manual Table 5-2). Where the class field lies is stated once, for the column.
    """
    extended = next(space for space in table.spaces if space.classes is not None)
    where = _positions(extended.framing.width, table.class_bits)
    rows = [(space, _framing(space, table), _classes(space), _length(space, table)) for space in table.spaces]
    return render.template("encoding_spaces.tex.j2", rows=rows, where=where)


def _framing(space: OpcodeSpace, table: OpcodeSpaceTable) -> str:
    return space.framing.text.replace(table.length.field, "")


def _classes(space: OpcodeSpace) -> str:
    if space.classes is None:
        return "--"
    return ", ".join(_range(item.start, item.end) for item in space.classes)


def _range(start: int, end: int) -> str:
    return str(start) if start == end else f"{start}--{end}"


def _positions(first: int, count: int) -> str:
    """Bits first..first+count-1 of the instruction stream, from bit 7 of byte 0, as byte and bit ranges."""
    parts = []
    position = first
    while position < first + count:
        byte, high = divmod(position, 8)
        taken = min(8 - high, first + count - position)
        msb, lsb = 7 - high, 7 - high - taken + 1
        parts.append(f"byte {byte} bit {msb}" if msb == lsb else f"byte {byte} bits {msb}..{lsb}")
        position += taken
    return ", ".join(parts)


def _length(space: OpcodeSpace, table: OpcodeSpaceTable) -> str:
    if not table.extended(space):
        return f"exactly {space.bytes}"
    return f"{space.bytes} through {table.max_length}"


def examples(render: Render, table: OpcodeSpaceTable, spec: IsaSpec) -> str:
    """For each opcode space the standard ISA uses, the opcode-space diagram of its first form in unit and instruction
    order, as that instruction's page draws it (manual 5.5).
    """
    chosen: dict[str, tuple[Instruction, int]] = {}
    for instruction in every_instruction(spec):
        for index, form in enumerate(instruction.forms):
            chosen.setdefault(form.opcode_space.path, (instruction, index))
    parts = []
    for space in table.spaces:
        if space.path in chosen:
            instruction, index = chosen[space.path]
            view = form_view(instruction, instruction.forms[index], index)
            view["rows"], view["syntax"] = view["rows"][:1], view["syntax"][:1]
            parts.append(render.template("encoding_diagrams.tex.j2", form=view))
    return "\n".join(parts)


# An opcode-space map bit that the row does not fix.
