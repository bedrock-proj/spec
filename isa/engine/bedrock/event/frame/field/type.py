"""Frame header field encoding the `FrameType` payload layout code (D5)."""

from __future__ import annotations

from typing import Literal

from bedrock.record.field import RecordField


class FrameTypeField(RecordField):
    """Metadata bit field holding `FRAME_TYPE` inside an event frame header slot."""

    kind: Literal["frame_type"]
