"""Event `FrameType` payload layouts and `FRAME_SIZE` calculation (D5, D7)."""

from __future__ import annotations

from pydantic import Field as PydanticField

from bedrock.declaration.entity import Entity
from bedrock.declaration.error import LoadError
from bedrock.declaration.reference import Ref
from bedrock.event.frame import Frame
from bedrock.event.frame.field.size import FrameSizeField
from bedrock.event.frame.field.type import FrameTypeField
from bedrock.record.slot.word import WordSlot


class FrameType(Entity):
    """Event frame payload shape (`event/frame_types/<name>/frame_type.yaml`)."""

    code: int = PydanticField(ge=0)
    payload_slots: tuple[Ref[WordSlot], ...] = ()

    @property
    def is_architectural_name(self) -> bool:
        return True

    @property
    def number(self) -> int:
        return self.code

    def payload_bytes(self, slot_bytes: int) -> int:
        """Unpadded byte length of all payload slots for a `slot_bytes` word size."""
        return len(self.payload_slots) * slot_bytes

    def allocated_bytes(self, frame: Frame, slot_bytes: int) -> int:
        """Payload bytes rounded up to `frame.align`."""
        raw = self.payload_bytes(slot_bytes)
        remainder = raw % frame.align
        return raw if remainder == 0 else raw + frame.align - remainder

    def total_bytes(self, frame: Frame, slot_bytes: int) -> int:
        """Total frame allocation in bytes including header slots and payload alignment."""
        return frame.place().size + self.allocated_bytes(frame, slot_bytes)

    def frame_size(self, frame: Frame, slot_bytes: int) -> int:
        """Encoded `FRAME_CONTROL.FRAME_SIZE` value in `slot_bytes` units."""
        total = self.total_bytes(frame, slot_bytes)
        if total % slot_bytes != 0:
            raise LoadError(f"{self.path}: total frame bytes {total} is not a multiple of {slot_bytes}")
        return total // slot_bytes

    def check(self, frame: Frame, slot_bytes: int) -> None:
        """Validate payload vocabulary membership and header field bit capacities."""
        allowed_paths = {slot.path for slot in frame.payload_slots}
        for slot_ref in self.payload_slots:
            if slot_ref.target.path not in allowed_paths:
                raise LoadError(f"{self.path}: {slot_ref.path} is not a payload slot of {frame.path}")
        size_bits = frame.header_field_width(FrameSizeField)
        if self.frame_size(frame, slot_bytes) >= 1 << size_bits:
            raise LoadError(f"{self.path}: computed FRAME_SIZE does not fit in {size_bits} bits")
        type_bits = frame.header_field_width(FrameTypeField)
        if self.code >= 1 << type_bits:
            raise LoadError(f"{self.path}: frame type code {self.code} does not fit in {type_bits} bits")
