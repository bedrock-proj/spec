"""Effective-address profiles (manual chapter 6): an index of each profile's compact encodings and extended
descriptors, a section for each form the profile declares, and, for a profile that shares forms, the forms it does not
use and its autoupdate forms drawn with its own amounts.
"""

from __future__ import annotations

import itertools
from dataclasses import dataclass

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

# The segment register of a memory form without a segment field: SS for an SP base, CS for a PC base, else DS.
SEGMENTS = {"SP": "SS", "PC": "CS"}
DEFAULT_SEGMENT = "DS"
SEGMENT_GROUP = "isa/registers/SEGMENT"


@dataclass(frozen=True)
class IndexRow:
    """One row of an index table: an encoding, the values it takes, its notation or, for an encoding without one, what
    it selects (summary), and its form.
    """

    bits: str
    values: str
    notation: str | None
    form: EaForm
    summary: str | None = None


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
    """Each compact encoding of the profile with the values it takes. An encoding with a size field is one row; its
    values are those of the values the field takes.
    """
    forms = [form for form in profile.all_forms if isinstance(form, CompactForm)]
    found: list[tuple[list[int], IndexRow]] = []
    for form in forms:
        encodings = form.encodings()
        for variant, notation in zip(form.variants, form.field_notations(), strict=True):
            values = sorted(
                value
                for encoding in encodings
                if encoding.variant is variant
                for value in encoding.pattern.values_in(profile.compact_bits - 1, 0)
            )
            summary = None if notation is not None else form.encoding_summary(variant, form.field_payload_name(variant))
            found.append((values, IndexRow(variant.encoding.text, _values(values), notation, form, summary)))
    rows = [row for _, row in sorted(found, key=lambda pair: pair[0])]
    return render.template("ea_compact.tex.j2", profile=profile, rows=rows)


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
    """Each compact variant, labelled with its notation when the form has more than one and the variant has one."""
    patterns = form.bit_patterns()
    if len(patterns) == 1 or not isinstance(form, CompactForm):
        return [("", pattern.text) for pattern in patterns]
    return [(notation or "", pattern.text) for notation, pattern in zip(form.field_notations(), patterns, strict=True)]


def _payload(form: EaForm) -> str:
    if isinstance(form, ExtendedForm):
        return "The displacement that the EXT encoding selects. It follows every extended descriptor."
    assert isinstance(form, CompactForm)
    names = [form.payload_name(found.payload) for found in form.encodings() if found.payload is not None]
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
        group = form.register_fields()[address.segment].group.get()
        return f"The register that {group.notation}({address.segment}) selects."
    base = address.base.target.get().name if isinstance(address.base, FixedRegister) else ""
    return _segment_link(SEGMENTS.get(base, DEFAULT_SEGMENT))


def _segment_link(name: str) -> str:
    return f"\\BedrockLink{{{label(f'{SEGMENT_GROUP}/{name}')}}}{{\\texttt{{{name}}}}}."


def _updates(form: EaForm, address: Address, amounts: tuple[UpdateAmount, UpdateAmount]) -> list[str]:
    """One sentence for each register the form updates."""
    fields = form.register_fields()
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


def _values(values: list[int]) -> str:
    """Sorted values: a range when they are contiguous, the first two and the last when they have one step between
    them (0x40, 0x44, ..., 0x7C), and each value otherwise.
    """
    steps = {second - first for first, second in itertools.pairwise(values)}
    if steps <= {1}:
        return _hex(values[0], values[-1])
    if len(steps) == 1 and len(values) > 2:
        return f"0x{values[0]:02X}, 0x{values[1]:02X}, \\ldots, 0x{values[-1]:02X}"
    return ", ".join(f"0x{value:02X}" for value in values)


def _hex(low: int, high: int) -> str:
    return f"0x{low:02X}" if low == high else f"0x{low:02X}--0x{high:02X}"
