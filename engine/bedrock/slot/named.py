from __future__ import annotations

from typing import ClassVar

from bedrock.collection import NamedByKeyMixin
from bedrock.entity import Entity
from bedrock.slot import SLOT_BYTES


class NamedSlot(Entity, NamedByKeyMixin):
    """One 64-bit slot known by its name (an event frame's ERROR_CODE)."""

    bytes: ClassVar[int] = SLOT_BYTES

    description: str
