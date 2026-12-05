"""The bitfields of the error code layouts."""

from __future__ import annotations

from bedrock.event.error_code import ErrorCode
from bedrock.sail.layout import Bitfield, bitfield
from bedrock.specification import Isa
from bedrock.unit import Unit


def bitfields(isa: Isa, unit: Unit) -> tuple[Bitfield, ...]:
    """The bitfield `<error code>_bits` of each error code, with the fields that `unit` declares."""
    return tuple(
        found
        for declared in isa.all(ErrorCode)
        for found in bitfield(isa, unit, declared, f"{declared.identity}_bits", declared.layout)
    )
