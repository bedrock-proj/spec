"""Frame header field encoding the allocated frame size in slot units (D5)."""

from __future__ import annotations

from typing import Literal

from bedrock.record.field import RecordField


class FrameSizeField(RecordField):
    """Metadata bit field holding `FRAME_SIZE` inside an event frame header slot."""

    kind: Literal["frame_size"]
