from __future__ import annotations

from pydantic import Field

from bedrock.entity import Entity
from bedrock.ref import Ref
from bedrock.slot.named import NamedSlot

PAYLOAD_ALIGN = 16


class FrameType(Entity):
    """A payload layout an event's frame appends after the header (manual Table 14-6). The rest is computed."""

    code: int = Field(ge=0)
    description: str
    payload_slots: list[Ref[NamedSlot]] = []

    @property
    def number(self) -> int:
        return self.code

    @property
    def payload_bytes(self) -> int:
        return sum(slot.get().bytes for slot in self.payload_slots)

    @property
    def allocated_bytes(self) -> int:
        return -(-self.payload_bytes // PAYLOAD_ALIGN) * PAYLOAD_ALIGN

    def total_bytes(self, header_bytes: int) -> int:
        return header_bytes + self.allocated_bytes

    def frame_size(self, header_bytes: int) -> int:
        """FRAME_CONTROL.FRAME_SIZE: the total in 8-byte units."""
        return self.total_bytes(header_bytes) // 8

    @property
    def last_slot(self) -> str | None:
        return self.payload_slots[-1].get().name if self.payload_slots else None
