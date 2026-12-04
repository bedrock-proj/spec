"""Slot lists: records of slots in order, whose offsets and padding follow from slot sizes and alignment."""

from __future__ import annotations

from dataclasses import dataclass

from pydantic import BaseModel, ConfigDict, Field

# A named slot, a packed slot and the slot of a register of fixed width are each one 64-bit unit; a narrower register
# is zero-extended in its slot.
SLOT_BYTES = 8


@dataclass(frozen=True)
class Placed:
    """One slot unit at its byte offset."""

    name: str
    offset: int
    size: int


def place(units: list[tuple[str, int, int]], align: int) -> tuple[list[Placed], int]:
    """Lays out (name, size, align) units in order; the total is padded to the record alignment."""
    placed: list[Placed] = []
    offset = 0
    for name, size, unit_align in units:
        offset = -(-offset // unit_align) * unit_align
        placed.append(Placed(name, offset, size))
        offset += size
    return placed, -(-offset // align) * align


class SlotListMixin(BaseModel):
    """A record of slots; align is the alignment of the whole record."""

    model_config = ConfigDict(extra="forbid", arbitrary_types_allowed=True)

    align: int = Field(gt=0)
