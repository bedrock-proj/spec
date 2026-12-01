"""Effective-address profiles (manual chapter 6): an index of each profile's compact encodings and extended
descriptors, a section for each form the profile declares, and, for a profile that shares forms, the forms it does not
use and its autoupdate forms drawn with its own amounts.
"""

from __future__ import annotations

import itertools
from dataclasses import dataclass

from bedrock.bits import BitPattern
from bedrock.document.bit_diagram import Segment, byte_strings, diagram_bytes, diagram_field
from bedrock.document.ea_flow import Flow, flow
from bedrock.ea.address import Address, FixedRegister, Update
from bedrock.ea.form import EaForm
from bedrock.ea.form.compact import CompactForm
from bedrock.ea.form.compact.escape import EscapeForm
from bedrock.ea.form.compact.memory import MemoryForm, PayloadRole
from bedrock.ea.form.extended import ExtendedForm
from bedrock.ea.kind import EA
from bedrock.ea.profile import EaProfile
from bedrock.ea.update import UpdateAmount
from bedrock.generator.document import Render
from bedrock.generator.latex import label
from bedrock.isa import IsaSpec
from bedrock.key.pattern import Pattern, uncovered
from bedrock.unit.scope import EaCompactPattern

# The segment register of a memory form without a segment field: SS for an SP base, CS for a PC base, else DS.
SEGMENTS = {"SP": "SS", "PC": "CS"}
DEFAULT_SEGMENT = "DS"
SEGMENT_GROUP = "isa/registers/SEGMENT"


@dataclass(frozen=True)
class IndexRow:
    """One row of an index table: an encoding, the values it takes, its notation and its form."""

    bits: str
    values: str
    notation: str
    form: EaForm


@dataclass(frozen=True)
class FormSection:
    """What the section of one form shows. anchored marks the section other pages link to."""

    form: EaForm
    heading: str
    anchored: bool
    notations: list[str]
    segment: str | None
    payload: str
    updates: list[str]
    # Bytes of a descriptor, or rows of one compact field each.
    descriptor: list[list[Segment]] | None
    fields: list[tuple[str, list[Segment]]]
    flow: Flow


def compact(render: Render, profile: EaProfile) -> str:
    """Each compact encoding of the profile, and the ranges of compact values that no form takes."""
    rows = [
        IndexRow(pattern.text, _values(pattern.text), notation, form)
        for form in profile.all_forms
        if isinstance(form, CompactForm)
        for pattern, notation in zip(form.bit_patterns(), form.notations(), strict=True)
    ]
    keys: list[Pattern[EaCompactPattern]] = [Pattern(BitPattern.parse(row.bits)) for row in rows]
    domain: Pattern[EaCompactPattern] = Pattern(BitPattern.parse("x" * profile.compact_bits))
    free = _merged([_range(bits) for bits in uncovered(keys, domain)])
    rows.sort(key=lambda row: _range(row.bits))
    return render.template("ea_compact.tex.j2", profile=profile, rows=rows, free=free)


def descriptors(render: Render, profile: EaProfile) -> str:
    """Each extended descriptor of the profile, shorter descriptors first."""
    found = [form for form in profile.all_forms if isinstance(form, ExtendedForm)]
    found.sort(key=lambda form: (form.descriptor_length(), _range(form.encoding.text)))
    rows = [IndexRow(" ".join(byte_strings(form.encoding.text)), "", form.notations()[0], form) for form in found]
    escapes = [form for form in profile.forms if isinstance(form, EscapeForm)]
    return render.template("ea_descriptors.tex.j2", profile=profile, rows=rows, escapes=escapes)


def forms(render: Render, profile: EaProfile) -> str:
    """A section for each form the profile declares. The EXT escape has none: the extended descriptors table is
    where a link to it goes.
    """
    sections = [_section(form, profile, True) for form in profile.forms if not isinstance(form, EscapeForm)]
    return render.template("ea_forms.tex.j2", sections=sections)


def unused(render: Render, profile: EaProfile, spec: IsaSpec) -> str:
    """The forms of the profile this one shares forms with that it does not use."""
    source = _source(profile, spec)
    used = {form.path for form in profile.all_forms}
    missing = [form for form in source.forms if form.path not in used]
    return render.template("ea_unused.tex.j2", profile=profile, source=source, forms=missing)


def updates(render: Render, profile: EaProfile) -> str:
    """A section for each shared autoupdate form, drawn with the profile's own update amounts."""
    shared = [ref.get() for ref in profile.shared]
    sections = [
        _section(form, profile, False) for form in shared if (address := _address(form)) and _has_update(address)
    ]
    return render.template("ea_forms.tex.j2", sections=sections)


def _section(form: EaForm, profile: EaProfile, anchored: bool) -> FormSection:
    address = _address(form)
    return FormSection(
        form=form,
        heading=_heading(form, profile),
        anchored=anchored,
        notations=list(dict.fromkeys(form.notations())),
        segment=_segment(form, address),
        payload=_payload(form),
        updates=_updates(form, address, profile.update.amounts) if address is not None else [],
        descriptor=diagram_bytes(form.encoding.text, []) if isinstance(form, ExtendedForm) else None,
        fields=[]
        if isinstance(form, ExtendedForm)
        else [(label, diagram_field(bits, [])) for label, bits in _rows(form)],
        flow=flow(form, profile.update.amounts),
    )


def _heading(form: EaForm, profile: EaProfile) -> str:
    """The kind (Compact, Extended) and the title; when other forms of the profile share the title, the update."""
    heading = f"{'Extended' if isinstance(form, ExtendedForm) else 'Compact'} {form.title}"
    address = _address(form)
    if address is not None and _has_update(address):
        return f"{heading} / {_update_name(address)}"
    siblings = [other for other in profile.all_forms if other.title == form.title and other is not form]
    return f"{heading} / Plain" if siblings else heading


def _address(form: EaForm) -> Address | None:
    return form.address if isinstance(form, (MemoryForm, ExtendedForm)) else None


def _has_update(address: Address) -> bool:
    return any(register is not None and register.update is not None for register in (address.base, address.index))


def _update_name(address: Address) -> str:
    update = next(r.update for r in (address.base, address.index) if r is not None and r.update is not None)
    return "Postincrement" if update is Update.POST_INC else "Predecrement"


def _rows(form: EaForm) -> list[tuple[str, str]]:
    """Each compact encoding, labelled with the payload it appends when the form has more than one encoding."""
    patterns = form.bit_patterns()
    if len(patterns) == 1:
        return [("", patterns[0].text)]
    return [(name or "", pattern.text) for name, pattern in zip(_payload_names(form), patterns, strict=True)]


def _payload_names(form: EaForm) -> list[str | None]:
    """The payload each compact encoding appends: disp8s, abs64, imm32s, immsf, or None."""
    if isinstance(form, MemoryForm):
        prefix = "abs" if form.role is PayloadRole.ABSOLUTE else "disp"
        return [v.payload.notation(prefix) if v.payload is not None else None for v in form.variants]
    return list(form.notations())


def _payload(form: EaForm) -> str:
    if isinstance(form, ExtendedForm):
        return "The displacement that the EXT encoding selects. It follows every extended descriptor."
    names = [name for name in _payload_names(form) if name is not None]
    if not names:
        return "None."
    if len(names) == 1:
        return f"{names[0]}."
    return f"{', '.join(names[:-1])} or {names[-1]}, as the encoding selects."


def _segment(form: EaForm, address: Address | None) -> str | None:
    """The segment register of a memory form; None for a form without a memory operand."""
    if isinstance(form, MemoryForm) and form.role is PayloadRole.ABSOLUTE:
        return _segment_link(DEFAULT_SEGMENT)
    if address is None:
        return None
    if address.segment is not None:
        group = dict(form.fields.labelled())[address.segment].group.get()
        return f"The register that {group.notation}({address.segment}) selects."
    base = address.base.target.get().name if isinstance(address.base, FixedRegister) else ""
    return _segment_link(SEGMENTS.get(base, DEFAULT_SEGMENT))


def _segment_link(name: str) -> str:
    return f"\\BedrockLink{{{label(f'{SEGMENT_GROUP}/{name}')}}}{{\\texttt{{{name}}}}}."


def _updates(form: EaForm, address: Address, amounts: tuple[UpdateAmount, UpdateAmount]) -> list[str]:
    """One sentence for each register the form updates."""
    fields = dict(form.fields.labelled())
    lines = []
    for register, amount in ((address.base, amounts[0]), (address.index, amounts[1])):
        if register is None or register.update is None:
            continue
        if isinstance(register, FixedRegister):
            name = register.target.get().name
        else:
            name = f"{fields[register.field].group.get().notation}({register.field})"
        if register.update is Update.POST_INC:
            lines.append(f"After use, {name} increases by {amount.description}.")
        else:
            lines.append(f"Before use, {name} decreases by {amount.description}.")
    return lines


def _source(profile: EaProfile, spec: IsaSpec) -> EaProfile:
    """The profile that declares the forms this profile shares. EaKind checks that it is one profile."""
    first = profile.shared[0].get()
    return next(found for unit in spec.units if (found := unit.content(EA)) is not None and first in found.forms)


def _range(bits: str) -> tuple[int, int]:
    """The lowest and the highest value of a bit string, with each bit but 0 and 1 free."""
    plain = bits.replace(" ", "")
    low = int("".join(bit if bit in "01" else "0" for bit in plain), 2)
    high = int("".join(bit if bit in "01" else "1" for bit in plain), 2)
    return low, high


def _values(bits: str) -> str:
    """The values of a bit string: a range when they are contiguous, the first two and the last when they have one step
    between them (0x40, 0x44, ..., 0x7C), and each value otherwise.
    """
    plain = bits.replace(" ", "")
    free = [index for index, bit in enumerate(plain) if bit not in "01"]
    values = sorted(
        int("".join(choice.get(index, bit) for index, bit in enumerate(plain)), 2)
        for number in range(1 << len(free))
        for choice in [{index: str((number >> place) & 1) for place, index in enumerate(reversed(free))}]
    )
    steps = {second - first for first, second in itertools.pairwise(values)}
    if steps <= {1}:
        return _hex(values[0], values[-1])
    if len(steps) == 1 and len(values) > 2:
        return f"0x{values[0]:02X}, 0x{values[1]:02X}, \\ldots, 0x{values[-1]:02X}"
    return ", ".join(f"0x{value:02X}" for value in values)


def _hex(low: int, high: int) -> str:
    return f"0x{low:02X}" if low == high else f"0x{low:02X}--0x{high:02X}"


def _merged(ranges: list[tuple[int, int]]) -> list[str]:
    """Contiguous value ranges joined, in hexadecimal."""
    joined: list[list[int]] = []
    for low, high in sorted(ranges):
        if joined and joined[-1][1] + 1 == low:
            joined[-1][1] = high
        else:
            joined.append([low, high])
    return [_hex(low, high) for low, high in joined]
