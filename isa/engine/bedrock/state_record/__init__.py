"""State records (manual 17): the record a SAVE-class instruction writes to memory for one owner's state."""

from __future__ import annotations

from pydantic import Field

from bedrock.slot_record import SlotRecord
from bedrock.slot_record.slot import RegisterSlot
from bedrock.state_record.slot import StatePackedSlot


class StateRecord(SlotRecord[RegisterSlot | StatePackedSlot]):
    """One owner's record. revision is the record format revision CPUID reports."""

    description: str
    revision: int = Field(ge=0)
