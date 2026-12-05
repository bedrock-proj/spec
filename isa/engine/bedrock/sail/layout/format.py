"""The bitfields of the formats that several declarations share."""

from __future__ import annotations

from bedrock.layout.format import Format
from bedrock.sail.layout import Bitfield, bitfield
from bedrock.specification import Isa
from bedrock.unit import Unit


def bitfields(isa: Isa, unit: Unit) -> tuple[Bitfield, ...]:
    """The bitfield `<format>_format_bits` of each format, with the fields that `unit` declares."""
    return tuple(
        found
        for declared in isa.all(Format)
        for found in bitfield(isa, unit, declared, f"{declared.identity}_format_bits", declared.layout)
    )
