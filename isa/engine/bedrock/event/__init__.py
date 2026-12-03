"""Architectural events (manual 14): classes, the events of the fixed-selector class, and what each frame holds."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import Field, PrivateAttr

from bedrock.attachment import Attachment, AttachmentOwnerMixin
from bedrock.entity import Entity
from bedrock.event.error_code import ErrorCode
from bedrock.event.frame_type import FrameType
from bedrock.event.saved_pc import SavedPc
from bedrock.ref import Ref

OWN = "own"


class Event(Entity, AttachmentOwnerMixin):
    """An event and its 24-bit selector. error_code names a shared error code, or own for error_code.yaml beside
    the event's file (U-143).
    """

    description: str
    selector: int = Field(ge=0)
    frame_type: Ref[FrameType]
    saved_pc: SavedPc
    error_code: Ref[ErrorCode] | Literal["own"] | None = Field(default=None, union_mode="left_to_right")

    _own_error_code: ErrorCode | None = PrivateAttr(default=None)

    @property
    def number(self) -> int:
        return self.selector

    @property
    def error_layout(self) -> ErrorCode | None:
        """The error code this event's ERROR_CODE slot holds. Needs resolved references."""
        if self.error_code == OWN:
            return self._own_error_code
        return self.error_code.get() if isinstance(self.error_code, Ref) else None

    def attachments(self) -> list[Attachment]:
        return [Attachment("error_code", ErrorCode, self._bind)] if self.error_code == OWN else []

    def attached(self) -> list[Any]:
        return [self._own_error_code] if self._own_error_code is not None else []

    def _bind(self, error_code: ErrorCode) -> None:
        self._own_error_code = error_code
