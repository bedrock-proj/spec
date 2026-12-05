"""The state records: the alignment of each one, and its size when no slot has an implementation width."""

from __future__ import annotations

from dataclasses import dataclass

from bedrock.record.slot import PackedSlot
from bedrock.record.state import StateRecord
from bedrock.sail.declaration.entity import lowercase
from bedrock.sail.layout import Bitfield, bitfield
from bedrock.specification import Isa
from bedrock.unit import Unit


@dataclass(frozen=True)
class StateRecordSail:
    name: str
    align: int
    size: int | None


def _name(unit: Unit, record: StateRecord) -> str:
    place = record.identity if record.place_kind is None else record.place_kind.value
    return lowercase(f"{unit.identity}_{place}")


def state_records(isa: Isa, unit: Unit) -> tuple[StateRecordSail, ...]:
    """Each state record that `unit` declares."""
    return tuple(
        StateRecordSail(
            name=_name(unit, record),
            align=record.align,
            size=record.place().size if all(found.rule is None for found in record.units) else None,
        )
        for record in isa.all(StateRecord)
        if isa.unit_of(record) is unit
    )


def bitfields(isa: Isa, unit: Unit) -> tuple[Bitfield, ...]:
    """The bitfield `state_<unit>_<record>_<slot>_bits` of each packed slot of a state record, with the fields
    `unit` declares.
    """
    found: list[Bitfield] = []
    for record in isa.all(StateRecord):
        home = isa.unit_of(record)
        assert home is not None
        for slot in record.slots:
            if isinstance(slot, PackedSlot):
                found += bitfield(isa, unit, slot, f"state_{_name(home, record)}_{slot.identity}_bits", slot.layout)
    return tuple(found)
