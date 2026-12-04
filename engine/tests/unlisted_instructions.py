"""The instructions that U-120 keeps out of the list files, registered in a copy of the spec so that the tests check
them as they check every listed instruction.

An instruction member directory whose listing does not name it joins the end of that listing, and each form of it
without variants takes a temporary encoding: the narrowest width each operand's own width check takes, and fixed bits
that select its opcode space and match no other encoding there.
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

from ruamel.yaml import YAML

from bedrock.bits import BitPattern
from bedrock.bits.key import Pattern
from bedrock.errors import LoadError
from bedrock.instruction import Instruction
from bedrock.instruction.form import Form
from bedrock.isa import read_isa
from bedrock.opcode_space import CLASS, OpcodeSpace
from bedrock.opcode_space.table import OpcodeSpaceTable

DECLARATION = "instruction.yaml"
# A payload operand's widths, narrowest first.
PAYLOAD_BITS = (8, 16, 32, 64)
# The width of a placeholder encoding: wider than any opcode space, so no listed encoding has it.
PLACEHOLDER_BITS = 64


def instruction_directories(isa: Path) -> Iterator[tuple[Path, Path]]:
    """Each instructions directory of the base and the extensions, with each instruction member directory in it."""
    units = [isa, *sorted(path for path in (isa / "extensions").iterdir() if path.is_dir())]
    for unit in units:
        directory = unit / "instructions"
        if directory.is_dir():
            for member in sorted(directory.iterdir()):
                if (member / DECLARATION).is_file():
                    yield directory, member


def listed(directory: Path) -> list[str]:
    """The members that the listing of an instructions directory names."""
    listing = directory / DECLARATION
    return (YAML(typ="safe").load(listing) or []) if listing.is_file() else []


def register_unlisted(root: Path) -> None:
    """Lists each unlisted instruction member of the spec at root and gives each of its forms without variants a
    temporary encoding. root is a copy of the spec: this rewrites its listings and those declarations.
    """
    yaml = YAML()
    declarations: dict[Path, dict[str, Any]] = {}
    for directory, member in instruction_directories(root / "isa"):
        if member.name not in listed(directory):
            with (directory / DECLARATION).open("a") as listing:
                listing.write(f"- {member.name}\n")
            declarations[member / DECLARATION] = yaml.load(member / DECLARATION)

    placeholders: dict[str, dict[str, Any]] = {}
    for data in declarations.values():
        for form in data.get("forms") or []:
            if not form.get("variants"):
                text = format(len(placeholders), f"0{PLACEHOLDER_BITS}b") + "".join(form.get("fields") or {})
                form["variants"] = [_variant(text, {name: PAYLOAD_BITS[0] for name in form.get("payload") or {}})]
                placeholders[text] = form
    _write(declarations)
    if not placeholders:
        return

    registry = read_isa(root).registry
    table = registry.one(OpcodeSpaceTable)
    forms = [form for entity in registry.all(Instruction) for form in entity.forms]
    taken: dict[str, list[Pattern[Any]]] = {}
    for form in forms:
        if form.variants[0].encoding.text not in placeholders:
            where = f"{form.opcode_space.path} form"
            taken.setdefault(form.opcode_space.path, []).extend(
                form.opcode_key(variant, where) for variant in form.variants
            )
    for form in forms:
        data = placeholders.get(form.variants[0].encoding.text)
        if data is not None:
            data["variants"] = [_temporary_variant(form, table, taken.setdefault(form.opcode_space.path, []))]
    _write(declarations)


def _variant(encoding: str, bits: dict[str, int]) -> dict[str, Any]:
    return {"encoding": encoding, "bits": bits} if bits else {"encoding": encoding}


def _write(declarations: dict[Path, dict[str, Any]]) -> None:
    """Writes each declaration back in the order it was written, its comments included."""
    yaml = YAML()
    yaml.width = 4096
    for path, data in declarations.items():
        yaml.dump(data, path)


def _temporary_variant(form: Form, table: OpcodeSpaceTable, taken: list[Pattern[Any]]) -> dict[str, Any]:
    """A variant of form whose encoding matches no pattern in taken, which then holds it too."""
    where = f"temporary encoding of a form in {form.opcode_space.path}"
    widths = {letter: _field_width(operand, letter, where) for letter, operand in form.fields.labelled()}
    bits = {operand.name: _payload_bits(operand, where) for operand in form.payload}
    space = form.opcode_space.get()
    fields = "".join(letter * width for letter, width in widths.items())
    for prefix in _prefixes(table, space, space.bits - len(fields)):
        encoding = BitPattern.parse(prefix + fields)
        candidate = Pattern(encoding)
        if _selects(table, space, encoding) and not any(candidate.conflicts(other) for other in taken):
            taken.append(candidate)
            return _variant(encoding.text, bits)
    raise LoadError(f"{where}: no free encoding of {len(fields)} field bits")


def _field_width(operand: Any, letter: str, where: str) -> int:
    """The narrowest field that the operand takes."""
    for width in range(1, PLACEHOLDER_BITS + 1):
        try:
            operand.check_field(letter, width, where)
        except LoadError:
            continue
        return width
    raise LoadError(f"{where}: field {letter} ({operand.name}) takes no width up to {PLACEHOLDER_BITS}")


def _payload_bits(operand: Any, where: str) -> int:
    """The narrowest payload width that the operand takes."""
    for bits in PAYLOAD_BITS:
        try:
            operand.check_bits(bits, where)
        except LoadError:
            continue
        return bits
    raise LoadError(f"{where}: payload {operand.name} takes none of the widths {PAYLOAD_BITS}")


def _prefixes(table: OpcodeSpaceTable, space: OpcodeSpace, width: int) -> Iterator[str]:
    """The fixed bits at the top of an encoding in space, width of them: the space's class values first when it has
    them (the class field is the top of its region), each value from the largest down.
    """
    if width < 0:
        return
    region = table.region(space)
    classes = region.allowed.get(CLASS)
    if classes is None:
        for value in range((1 << width) - 1, -1, -1):
            yield format(value, f"0{width}b") if width else ""
        return
    run = region.pattern.run(CLASS)
    rest = width - run.width
    if rest < 0 or run.msb != space.bits - 1:
        return
    for selected in sorted(classes, reverse=True):
        for value in range((1 << rest) - 1, -1, -1):
            yield format(selected, f"0{run.width}b") + (format(value, f"0{rest}b") if rest else "")


def _selects(table: OpcodeSpaceTable, space: OpcodeSpace, encoding: BitPattern) -> bool:
    try:
        table.check(space, encoding, "temporary encoding")
    except LoadError:
        return False
    return True
