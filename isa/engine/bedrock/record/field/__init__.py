"""Abstract bit field placed inside a record's `PackedSlot` (D5)."""

from __future__ import annotations

from abc import ABC
from typing import Self

from bedrock.layout.field import Field


class RecordField(Field, ABC):
    """Abstract base for typed bit fields inside packed record slots."""

    def __new__(cls, *args: object, **kwargs: object) -> Self:
        if cls is RecordField:
            raise TypeError("RecordField is abstract and must be subclassed")
        return super().__new__(cls)


from bedrock.record.field.presence import PresenceField, SlotSpan  # noqa: E402
from bedrock.record.field.value import ValueField  # noqa: E402

__all__ = ["PresenceField", "RecordField", "SlotSpan", "ValueField"]
