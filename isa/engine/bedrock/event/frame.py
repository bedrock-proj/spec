"""The architectural event frame (manual 14.6): the fixed header every frame begins with and the payload slots."""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from bedrock.bits.field import BitField
from bedrock.collection import Collection
from bedrock.key.name import Name
from bedrock.key.scope import CollectionScope
from bedrock.slot.named import NamedSlot
from bedrock.slot.packed import PackedSlot
from bedrock.slot_record import SlotRecord
from bedrock.slot_record.field import ValueField
from bedrock.slot_record.slot import RegisterSlot

# What a frame header field describes instead of holding a register.
FrameMetaKind = Literal["frame_size", "frame_type", "event_code"]


class FrameMetaField(BitField):
    """A header field that describes the frame or the event rather than holding a register."""

    kind: FrameMetaKind


class FramePackedSlot(PackedSlot[ValueField | FrameMetaField]):
    """A header slot of packed register values and frame metadata."""

    description: str


class EventFrame(SlotRecord[RegisterSlot | FramePackedSlot | NamedSlot]):
    """event/frame.yaml. slots is the fixed header; payload_slots names the slots a frame type may append."""

    description: str
    payload_slots: Collection[Name[CollectionScope], NamedSlot] = Field(default_factory=lambda: Collection((), ()))

    def meta_field_width(self, kind: FrameMetaKind) -> int:
        """The width of the header field of a metadata kind."""
        for slot in self.slots:
            if isinstance(slot, FramePackedSlot):
                for letter, field in slot.fields.labelled():
                    if isinstance(field, FrameMetaField) and field.kind == kind:
                        return slot.field_width(letter)
        raise LookupError(kind)
