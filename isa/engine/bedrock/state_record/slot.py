from __future__ import annotations

from pydantic import Field

from bedrock.slot.packed import PackedSlot
from bedrock.slot_record.field import PresenceField, ValueField


class StatePackedSlot(PackedSlot[ValueField | PresenceField]):
    """A state-record slot of packed register values and presence bits."""

    align: int | None = Field(default=None, gt=0)
