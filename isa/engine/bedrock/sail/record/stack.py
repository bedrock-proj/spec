"""The stack records: the alignment, size and slots of each one, and the release that moves the stack pointer past
it (U-241).
"""

from __future__ import annotations

from dataclasses import dataclass

from bedrock.record.stack import StackRecord
from bedrock.role import Role
from bedrock.sail.declaration.entity import identifier, lowercase
from bedrock.size import BYTE
from bedrock.specification import Isa
from bedrock.unit import Unit


@dataclass(frozen=True)
class StackSlotSail:
    name: str
    bits: int


@dataclass(frozen=True)
class StackRecordSail:
    name: str
    release: str
    align: int
    size: int
    slots: tuple[StackSlotSail, ...]
    stack_pointer: str
    address_bits: int


def _sail(isa: Isa, record: StackRecord) -> StackRecordSail:
    placement = record.place()
    return StackRecordSail(
        name=lowercase(record.identity),
        release=f"release_{identifier(record.identity)}",
        align=record.align,
        size=placement.size,
        slots=tuple(StackSlotSail(lowercase(placed.name), placed.size * BYTE) for placed in placement.slots),
        stack_pointer=identifier(isa.register_by_role(Role.STACK_POINTER).identity),
        address_bits=isa.address_bits,
    )


def stack_records(isa: Isa, unit: Unit) -> tuple[StackRecordSail, ...]:
    """Each stack record that `unit` declares."""
    return tuple(_sail(isa, record) for record in isa.all_stack_records() if isa.unit_of(record) is unit)
