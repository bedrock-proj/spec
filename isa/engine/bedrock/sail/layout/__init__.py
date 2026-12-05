"""The bitfield of a bit layout. A unit's bitfield of a layout holds the fields that the unit declares, so the
fields that an extension adds to another unit's layout (`augments`) go to a bitfield of the extension's own (U-089).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from bedrock.declaration.entity import Entity
from bedrock.layout import Layout
from bedrock.sail.declaration.entity import identifier, lowercase
from bedrock.specification import Isa
from bedrock.unit import Unit


@dataclass(frozen=True)
class BitfieldField:
    name: str
    msb: int
    lsb: int


@dataclass(frozen=True)
class Bitfield:
    name: str
    width: int
    fields: tuple[BitfieldField, ...]


def declared_by(isa: Isa, unit: Unit, owner: Entity, layout: Layout[Any]) -> tuple[Any, ...]:
    """The fields of `layout`, the layout of `owner`, that `unit` declares."""
    home = isa.unit_of(owner)
    return tuple(field for _, field in layout.labelled() if (isa.unit_of(field) or home) is unit)


def bitfield(isa: Isa, unit: Unit, owner: Entity, name: str, layout: Layout[Any] | None) -> tuple[Bitfield, ...]:
    """The bitfield `name` of the fields that `owner` declares in `layout` when `unit` declares `owner`, or the
    bitfield `name_<unit>` of the fields that `unit` adds to it; none when `unit` declares none of its fields.
    """
    if layout is None:
        return ()
    fields = declared_by(isa, unit, owner, layout)
    if not fields:
        return ()
    spelled = lowercase(name) if isa.unit_of(owner) is unit else lowercase(f"{name}_{unit.package_name}")
    return (
        Bitfield(
            name=spelled,
            width=layout.width,
            fields=tuple(BitfieldField(identifier(field.identity), field.bits.msb, field.bits.lsb) for field in fields),
        ),
    )
