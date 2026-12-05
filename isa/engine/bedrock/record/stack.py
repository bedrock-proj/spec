"""Instruction `StackRecord` declarations (`stack_records/<name>/stack_record.yaml`, D5)."""

from __future__ import annotations

from pydantic import field_validator

from bedrock.record import Record, parse_record_slots
from bedrock.record.slot import RecordSlot, RegisterRangeSlot, RegisterSlot, WordSlot

StackSlot = RegisterSlot | RegisterRangeSlot | WordSlot


class StackRecord(Record[StackSlot]):
    """Ordered stack memory layout from lowest address upward."""

    @field_validator("slots", mode="before")
    @classmethod
    def _parse_slots(cls, raw: object) -> list[RecordSlot]:
        return parse_record_slots(raw, packed_model=None, allow_word=True, allow_range=True)
