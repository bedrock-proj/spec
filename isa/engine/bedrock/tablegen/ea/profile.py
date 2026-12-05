"""The encodings of the EA forms of each profile, which the decoder and encoder read."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

from bedrock.declaration.error import LoadError
from bedrock.declaration.key import Pattern
from bedrock.ea.address import Address, FieldRegister, FixedRegister, Update
from bedrock.ea.form import Form
from bedrock.ea.form.compact import CompactForm
from bedrock.ea.form.extended import ExtendedForm
from bedrock.ea.profile import Profile
from bedrock.register.group import RegisterGroup
from bedrock.specification import Isa
from bedrock.tablegen.declaration.entity import identifier
from bedrock.tablegen.register.group import group_class

# The update kinds of the target's EA tables.
_UPDATES: Mapping[Update | None, str] = {
    None: "EANoUpdate",
    Update.POST_INC: "EAPostIncrement",
    Update.PRE_DEC: "EAPreDecrement",
}


@dataclass(frozen=True)
class Field:
    """The bits of a register field of an EA encoding and the class of the registers it selects; no bits for none."""

    lsb: int
    width: int
    register_class: str | None


@dataclass(frozen=True)
class Encoding:
    profile: str
    form: str
    index: int
    kind: str
    width: int
    fixed_mask: int
    fixed_value: int
    descriptor_bytes: int
    payload_bits: int
    signed: int
    segment: Field
    base: Field
    fixed_base: str | None
    base_update: str
    index_field: Field
    index_update: str


def form_kind(form: Form) -> str:
    """The target's name of the kind of `form`: `EA` and the kind in PascalCase."""
    return "EA" + "".join(word.capitalize() for word in form.kind.split("_"))


def pointer_group(isa: Isa) -> RegisterGroup:
    """The one register group whose registers the base fields of the EA forms select."""
    found = {
        address.base.field.target.group.target.path: address.base.field.target.group.target
        for profile in isa.all(Profile)
        for form in profile.all_forms
        if (address := form.memory_address()) is not None and isinstance(address.base, FieldRegister)
    }
    if len(found) != 1:
        raise LoadError(f"the base fields of the EA forms select {sorted(found) or 'no group'}, not one group")
    (group,) = found.values()
    return group


def _field(form: Form, pattern: Pattern, letter: str | None) -> Field:
    if letter is None:
        return Field(0, 0, None)
    run = pattern.single_run(letter)
    return Field(run.lsb, run.width, group_class(form.register_fields()[letter].group.target))


def _encoding(
    profile: Profile,
    index: int,
    form: Form,
    address: Address | None,
    pattern: Pattern,
    descriptor_bytes: int,
    payload_bits: int,
    signed: bool,
) -> Encoding:
    base = address.base if address is not None else None
    index_part = address.index if address is not None else None
    segment = address.segment_field if address is not None else None
    mask, value = pattern.fixed_mask_and_value()
    return Encoding(
        profile=identifier(profile.identity),
        form=form.identity,
        index=index,
        kind=form_kind(form),
        width=pattern.width,
        fixed_mask=mask,
        fixed_value=value,
        descriptor_bytes=descriptor_bytes,
        payload_bits=payload_bits,
        signed=int(signed),
        segment=_field(form, pattern, segment.name if segment is not None else None),
        base=_field(form, pattern, base.field.name if isinstance(base, FieldRegister) else None),
        fixed_base=identifier(base.target.target.identity) if isinstance(base, FixedRegister) else None,
        base_update=_UPDATES[base.update if base is not None else None],
        index_field=_field(form, pattern, index_part.field.name if index_part is not None else None),
        index_update=_UPDATES[index_part.update if index_part is not None else None],
    )


def encodings(isa: Isa) -> tuple[Encoding, ...]:
    """One encoding for each compact variant and each extended form of each profile."""
    found: list[Encoding] = []
    for profile in isa.all(Profile):
        for index, form in enumerate(profile.all_forms):
            if isinstance(form, CompactForm):
                for encoding in form.encodings(isa.address_bits):
                    payload = encoding.payload
                    found.append(
                        _encoding(
                            profile,
                            index,
                            form,
                            form.memory_address(),
                            encoding.pattern,
                            form.descriptor_bytes(encoding.variant),
                            0 if payload is None else payload.bits,
                            payload is not None and payload.signed,
                        )
                    )
            elif isinstance(form, ExtendedForm):
                found.append(_encoding(profile, index, form, form.address, form.encoding, 0, 0, False))
            else:
                raise LoadError(f"{form.path}: the TableGen generator cannot write encodings of {type(form).__name__}")
    return tuple(found)
