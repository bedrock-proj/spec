"""Abstract bit field placed inside a record's `PackedSlot` (D5)."""

from __future__ import annotations

from abc import ABC

from bedrock.layout.field import Field


class RecordField(Field, ABC):
    """Abstract base for typed bit fields inside packed record slots."""


from bedrock.record.field.presence import PresenceField, SlotSpan  # noqa: E402
from bedrock.record.field.value import ValueField  # noqa: E402

__all__ = ["PresenceField", "RecordField", "SlotSpan", "ValueField"]
