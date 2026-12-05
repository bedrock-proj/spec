"""Save/restore `StateRecord` declarations (`state_records/{user,supervisor}.yaml`, D5)."""

from __future__ import annotations

from enum import StrEnum
from typing import Annotated

from pydantic import Field, field_validator

from bedrock.record import Record, parse_record_slots
from bedrock.record.field import PresenceField, ValueField
from bedrock.record.slot import PackedSlot, RecordSlot, RegisterRangeSlot, RegisterSlot


class StateRecordPlace(StrEnum):
    """Architectural privilege boundary selecting a unit's state record."""

    USER = "user"
    SUPERVISOR = "supervisor"


StatePackedField = Annotated[ValueField | PresenceField, Field(discriminator="kind")]
StateSlot = RegisterSlot | RegisterRangeSlot | PackedSlot[StatePackedField]


class StateRecord(Record[StateSlot]):
    """Unit state save/restore record supporting registers, register ranges, and packed slots."""

    place_kind: StateRecordPlace | None = None

    @field_validator("slots", mode="before")
    @classmethod
    def _parse_slots(cls, raw: object) -> list[RecordSlot]:
        return parse_record_slots(raw, packed_model=PackedSlot[StatePackedField], allow_word=False, allow_range=True)
