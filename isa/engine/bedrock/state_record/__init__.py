"""State records (manual 17): the memory image a SAVE-class instruction writes for one owner's state."""

from __future__ import annotations

from dataclasses import dataclass

from pydantic import Field, PrivateAttr

from bedrock.collection import Collection
from bedrock.entity import Entity
from bedrock.key.slot import Slot
from bedrock.register.width import WidthRule
from bedrock.slot import Placed, SlotListMixin, place
from bedrock.state_record.slot import RecordPackedSlot, RegisterSlot

# A slot of a register of fixed width is one zero-extended 64-bit unit.
FIXED_SLOT_BYTES = 8


@dataclass(frozen=True)
class Unit:
    """One slot unit: a register of a register slot, or a packed slot. rule gives a width the implementation picks."""

    name: str
    align: int
    fixed_bytes: int
    rule: WidthRule | None = None

    def size(self, value: int) -> int:
        return self.rule.bits(value) // 8 if self.rule is not None else self.fixed_bytes


class StateRecord(Entity, SlotListMixin):
    """One owner's record. revision is the record format revision CPUID reports."""

    description: str
    revision: int = Field(ge=0)
    slots: Collection[Slot, RegisterSlot | RecordPackedSlot] = Field(default_factory=lambda: Collection((), ()))

    _units: list[Unit] = PrivateAttr(default_factory=list)

    @property
    def units(self) -> list[Unit]:
        """The slot units in order. Set by the state-record kind once references are resolved."""
        return list(self._units)

    def layout(self, value: int = 0) -> tuple[list[Placed], int]:
        """Each unit's offset and size, and the record size, for the implementation value (VLEN) width rules read."""
        return place([(unit.name, unit.size(value), unit.align) for unit in self._units], self.align)
