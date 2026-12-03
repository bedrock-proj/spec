"""The tables that the target's C++ code reads instead of writing encodings down: opcode spaces, the length field
and the encodings of the EA forms of each profile.
"""

from __future__ import annotations

from collections.abc import Mapping

from bedrock.ea.address import Address, FieldRegister, FixedRegister, Update
from bedrock.ea.form import EaForm
from bedrock.ea.form.compact import CompactForm
from bedrock.ea.form.extended import ExtendedForm
from bedrock.ea.kind import EaKind
from bedrock.ea.profile import EaProfile
from bedrock.errors import LoadError
from bedrock.isa import IsaSpec
from bedrock.opcode_space.table import OpcodeSpaceTable
from bedrock.register.group import RegisterGroup
from bedrock.tablegen.register import Registers, register_name
from bedrock.tablegen.td import Record, code, identifier, string

# The TableGen class of each EA form kind of the base ISA, as the target's BedrockClasses.td defines it. An extension
# adds its kinds through EA_FORM_KINDS of its tablegen module.
KINDS = {
    "memory": "EAMemory",
    "immediate": "EAImmediate",
    "escape": "EAEscape",
    "extended": "EAExtended",
}
UPDATES = {None: "EANoUpdate", Update.POST_INC: "EAPostIncrement", Update.PRE_DEC: "EAPreDecrement"}


def opcode_space_table(spec: IsaSpec) -> OpcodeSpaceTable:
    table = spec.base.content(next(kind for kind, _ in spec.base.contents() if kind.name == "opcode_space"))
    assert isinstance(table, OpcodeSpaceTable)
    return table


def profiles(spec: IsaSpec) -> list[EaProfile]:
    return [content for unit in spec.units for kind, content in unit.contents() if isinstance(kind, EaKind)]


def profile_name(profile: EaProfile) -> str:
    return identifier(profile.identity)


def pointer_group(spec: IsaSpec) -> RegisterGroup:
    """The group whose registers hold addresses: the one group that the base fields of the EA forms select."""
    found = {
        form.register_fields()[address.base.field].group.get().path: form.register_fields()[
            address.base.field
        ].group.get()
        for profile in profiles(spec)
        for form in profile.all_forms
        if (address := form.memory_address()) is not None and isinstance(address.base, FieldRegister)
    }
    if len(found) != 1:
        raise LoadError(f"the base fields of the EA forms select {sorted(found) or 'no group'}, not one group")
    (group,) = found.values()
    return group


def _run(pattern: str, letter: str) -> tuple[int, int]:
    """The lowest bit and the width of the letter's bits in pattern, written from its highest bit; (0, 0) without it."""
    if letter not in pattern:
        return 0, 0
    first, last = pattern.index(letter), pattern.rindex(letter)
    if pattern[first : last + 1] != letter * (last + 1 - first):
        raise LoadError(f"the bits of field {letter} in {pattern} are not one run")
    return len(pattern) - 1 - last, last + 1 - first


def _mask_value(pattern: str) -> tuple[int, int]:
    mask = int("".join("1" if bit in "01" else "0" for bit in pattern), 2)
    value = int("".join(bit if bit in "01" else "0" for bit in pattern), 2)
    return mask, value


def _field_class(form: EaForm, letter: str | None) -> str:
    """The register class ID of the group that a register field selects from, or 0 without a field."""
    if letter is None:
        return code("0")
    group = form.register_fields()[letter].group.get()
    return code(f"Bedrock::{Registers.group_class(group)}RegClassID")


def _address(form: EaForm, address: Address | None, pattern: str) -> list[str]:
    """The segment, base and index fields of an encoding row: lowest bit, width and class of each, the fixed base and
    the updates.
    """
    segment = address.segment if address is not None else None
    base = address.base if address is not None else None
    index = address.index if address is not None else None
    base_letter = base.field if isinstance(base, FieldRegister) else None
    index_letter = index.field if index is not None else None
    segment_run = _run(pattern, segment) if segment is not None else (0, 0)
    base_run = _run(pattern, base_letter) if base_letter is not None else (0, 0)
    index_run = _run(pattern, index_letter) if index_letter is not None else (0, 0)
    fixed = f"Bedrock::{register_name(base.target.get())}" if isinstance(base, FixedRegister) else "Bedrock::NoRegister"
    return [
        str(segment_run[0]),
        str(segment_run[1]),
        _field_class(form, segment),
        str(base_run[0]),
        str(base_run[1]),
        _field_class(form, base_letter),
        code(fixed),
        UPDATES[base.update if base is not None else None],
        str(index_run[0]),
        str(index_run[1]),
        _field_class(form, index_letter),
        UPDATES[index.update if index is not None else None],
    ]


def _encoding_rows(profile: EaProfile, kinds: Mapping[str, str]) -> list[Record]:
    rows: list[Record] = []
    for index, form in enumerate(profile.all_forms):
        rows.extend(_form_rows(profile, index, form, kinds))
    return rows


def _row(profile: EaProfile, index: int, form: EaForm, kind: str, bits: int, pattern: str, rest: list[str]) -> Record:
    mask, value = _mask_value(pattern)
    head = [
        string(profile_name(profile)),
        string(form.identity),
        str(index),
        kind,
        str(bits),
        str(mask),
        str(value),
    ]
    return Record("", [f"BedrockEAEncoding<{', '.join(head + rest)}>"])


def _form_rows(profile: EaProfile, index: int, form: EaForm, kinds: Mapping[str, str]) -> list[Record]:
    """kinds maps each EA form kind to its TableGen class."""
    if form.kind not in kinds:
        raise LoadError(f"{form.path}: the TableGen generator has no EA form kind {form.kind}")
    kind = kinds[form.kind]
    if isinstance(form, CompactForm):
        rows = []
        for found in form.encodings():
            payload = found.payload
            payload_bits = 0 if payload is None else payload.bits
            signed = 1 if payload is not None and payload.signed else 0
            descriptor = form.descriptor_bytes(found.variant)
            pattern = found.pattern.text
            rows.append(
                _row(
                    profile,
                    index,
                    form,
                    kind,
                    profile.compact_bits,
                    pattern,
                    [str(descriptor), str(payload_bits), str(signed)] + _address(form, form.memory_address(), pattern),
                )
            )
        return rows
    if isinstance(form, ExtendedForm):
        pattern = form.encoding.text
        return [
            _row(
                profile,
                index,
                form,
                kind,
                len(pattern),
                pattern,
                ["0", "0", "0"] + _address(form, form.address, pattern),
            )
        ]
    raise LoadError(f"{form.path}: the TableGen generator cannot write the encodings of {type(form).__name__}")


def records(spec: IsaSpec, kinds: Mapping[str, str]) -> list[Record]:
    """The opcode spaces, the length field and the EA encodings; kinds maps each EA form kind to its TableGen class."""
    table = opcode_space_table(spec)
    found: list[Record] = []
    for space in table.spaces:
        framing = space.framing.text
        classes = space.classes or []
        if len(classes) > 1:
            raise LoadError(f"{space.path}: the TableGen generator takes one class range per opcode space")
        has, low, high = (1, classes[0].start, classes[0].end) if classes else (0, 0, 0)
        mask, value = _mask_value(framing.ljust(8, "-"))
        found.append(
            Record(
                "",
                [
                    f"BedrockOpcodeSpace<{string(space.name)}, {len(framing)}, {mask}, {value}, {has}, "
                    f"{table.class_bits}, {low}, {high}, {space.bytes}>"
                ],
            )
        )
    length = table.length
    framing = next(space.framing.text for space in table.spaces if length.field in space.framing.text)
    low, width = _run(framing.ljust(8, "-"), length.field)
    (invalid,) = length.invalid
    found.append(Record("", [f"BedrockLengthField<{low}, {width}, {length.base}, {invalid}>"]))
    for profile in profiles(spec):
        found.extend(_encoding_rows(profile, kinds))
    return found
