"""The EA profiles: an enum of each profile's forms, and the decode of a compact or extended descriptor into the
form, the bytes of its descriptor and its payload (U-012, U-269). The extended decode takes the bits of the longest
extended descriptor, and a shorter descriptor matches its leading bytes.
"""

from __future__ import annotations

from dataclasses import dataclass

from bedrock.ea.form.compact import CompactForm
from bedrock.ea.form.extended import ExtendedForm
from bedrock.ea.profile import Profile
from bedrock.sail.declaration.entity import identifier, lowercase
from bedrock.specification import Isa
from bedrock.unit import Unit


@dataclass(frozen=True)
class DescriptorSail:
    """A descriptor whose bits under `mask` are `value`: the form `form`, with its bytes and payload."""

    form: str
    mask: int
    value: int
    descriptor_bytes: int
    payload_bits: int
    payload_signed: bool
    address: bool


@dataclass(frozen=True)
class ProfileSail:
    name: str
    forms: tuple[str, ...]
    compact_bits: int
    extended_bits: int | None
    compact: tuple[DescriptorSail, ...]
    extended: tuple[DescriptorSail, ...]


def _sail(isa: Isa, profile: Profile) -> ProfileSail:
    compact: list[DescriptorSail] = []
    extended: list[DescriptorSail] = []
    widths = [form.encoding.width for form in profile.all_forms if isinstance(form, ExtendedForm)]
    extended_bits = max(widths) if widths else None
    for form in profile.all_forms:
        name = f"{identifier(profile.identity)}_{identifier(form.identity)}"
        address = form.memory_address() is not None
        if isinstance(form, CompactForm):
            for encoding in form.encodings(isa.address_bits):
                mask, value = encoding.pattern.fixed_mask_and_value()
                payload = encoding.payload
                compact.append(
                    DescriptorSail(
                        form=name,
                        mask=mask,
                        value=value,
                        descriptor_bytes=form.descriptor_bytes(encoding.variant),
                        payload_bits=0 if payload is None else payload.bits,
                        payload_signed=payload is not None and payload.signed,
                        address=address,
                    )
                )
        elif isinstance(form, ExtendedForm) and extended_bits is not None:
            mask, value = form.encoding.fixed_mask_and_value()
            shift = extended_bits - form.encoding.width
            extended.append(
                DescriptorSail(name, mask << shift, value << shift, form.descriptor_length(), 0, False, address)
            )
    return ProfileSail(
        name=lowercase(profile.identity),
        forms=tuple(dict.fromkeys(found.form for found in (*compact, *extended))),
        compact_bits=profile.compact_bits,
        extended_bits=extended_bits,
        compact=tuple(compact),
        extended=tuple(extended),
    )


def profiles(isa: Isa, unit: Unit) -> tuple[ProfileSail, ...]:
    """Each EA profile that `unit` declares."""
    return tuple(_sail(isa, profile) for profile in isa.all(Profile) if isa.unit_of(profile) is unit)
