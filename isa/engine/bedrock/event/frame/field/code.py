"""Frame header field encoding the 32-bit architectural event code (D5)."""

from __future__ import annotations

from typing import Literal

from bedrock.record.field import RecordField


class EventCodeField(RecordField):
    """Metadata bit field holding `EVENT_CODE` inside an event frame header slot."""

    kind: Literal["event_code"]
