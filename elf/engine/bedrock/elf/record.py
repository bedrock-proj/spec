"""A record of the ELF ABI whose slots are words (U-161): the reserved GOT entries, a TLS descriptor and the thread
control block. Its declaration writes the slots as a mapping from each slot's identifier to the slot; the order of the
mapping is the order of the slots, and the record computes their offsets (D5, D7).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from pydantic import field_validator

from bedrock.record import Record
from bedrock.record.slot import WordSlot


@dataclass(frozen=True)
class SlotRow:
    """A slot at its offset; number is its position, which is the entry number of a word."""

    number: int
    offset: int
    slot: WordSlot


class WordRecord(Record[WordSlot]):
    """A record of word slots."""

    @field_validator("slots", mode="before")
    @classmethod
    def _slots(cls, raw: object) -> object:
        """Each `identifier: {name?, description}` entry of the declaration as a word slot."""
        if not isinstance(raw, dict):
            return raw
        slots: list[dict[str, Any]] = []
        for identifier, body in raw.items():
            if not isinstance(body, dict):
                raise ValueError(f"slot {identifier!r} must be a mapping")
            named = {"identifier": identifier, **body} if "name" in body else {"name": identifier, **body}
            slots.append(named)
        return slots

    def rows(self) -> tuple[SlotRow, ...]:
        """Each slot at its offset, in order. Needs the slots checked."""
        placement = self.place()
        return tuple(
            SlotRow(number, placed.offset, slot)
            for number, (placed, slot) in enumerate(zip(placement.slots, self.slots, strict=True))
        )

    def size(self) -> int:
        """The byte size of the record. Needs the slots checked."""
        return self.place().size
