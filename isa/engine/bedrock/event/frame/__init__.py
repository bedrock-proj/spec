"""Architectural event `Frame` header record and payload slot vocabulary (D5)."""

from __future__ import annotations

from typing import Annotated

from pydantic import ConfigDict, Field, field_validator

from bedrock.declaration.collection import Collection, collection_from_mapping, empty_collection
from bedrock.declaration.error import LoadError
from bedrock.declaration.key.name import Name
from bedrock.declaration.specification import Spec
from bedrock.event.frame.field import EventCodeField, FrameSizeField, FrameTypeField
from bedrock.record import Record, parse_record_slots
from bedrock.record.field import RecordField, ValueField
from bedrock.record.slot import PackedSlot, RecordSlot, RegisterRangeSlot, RegisterSlot, WordSlot

FramePackedField = Annotated[
    ValueField | FrameTypeField | FrameSizeField | EventCodeField,
    Field(discriminator="kind"),
]
FrameHeaderSlot = RegisterSlot | RegisterRangeSlot | PackedSlot[FramePackedField] | WordSlot


class Frame(Record[FrameHeaderSlot]):
    """Event frame declaration (`event/frame.yaml`) owning fixed header slots and payload slot vocabulary."""

    model_config = ConfigDict(extra="forbid", arbitrary_types_allowed=True)

    payload_slots: Collection[Name, WordSlot] = Field(
        default_factory=lambda: empty_collection("payload_slots", WordSlot)
    )

    @field_validator("slots", mode="before")
    @classmethod
    def _parse_header_slots(cls, raw: object) -> list[RecordSlot]:
        return parse_record_slots(raw, packed_model=PackedSlot[FramePackedField], allow_word=True, allow_range=True)

    @field_validator("payload_slots", mode="before")
    @classmethod
    def _parse_payload_slots(cls, raw: object) -> Collection[Name, WordSlot]:
        return collection_from_mapping(
            raw,
            section="payload_slots",
            element_type=WordSlot,
            source_file="frame.yaml",
        )

    def register_slots(self, spec: Spec) -> None:
        """Bind and register header slots, header packed fields, and payload vocabulary slots."""
        super().register_slots(spec)
        for slot in self.payload_slots:
            slot.bind_location(self.path.member(slot.identity), self.source_file, self.owner_path)
            spec.register(slot)

    def header_field_width(self, field_cls: type[RecordField]) -> int:
        """Return bit width of the first header packed field matching `field_cls`."""
        for slot in self.slots:
            if isinstance(slot, PackedSlot) and slot.layout is not None:
                for _, field in slot.layout.labelled():
                    if isinstance(field, field_cls):
                        return field.width
        raise LoadError(f"{self.path}: missing header field of type {field_cls.__name__}")
