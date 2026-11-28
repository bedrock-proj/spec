"""Stack records: the layout of the memory an instruction reads from or writes to the stack."""

from __future__ import annotations

from bedrock.slot.named import NamedSlot
from bedrock.slot_record import SlotRecord
from bedrock.slot_record.slot import RegisterSlot


class StackRecord(SlotRecord[RegisterSlot | NamedSlot]):
    """The slots in address order from the lowest address."""

    description: str
