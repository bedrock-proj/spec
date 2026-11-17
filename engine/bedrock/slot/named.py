from __future__ import annotations

from typing import ClassVar

from bedrock.entity import Entity


class NamedSlot(Entity):
    """One 64-bit slot known by its name (an event frame's PADDING or ERROR_CODE)."""

    named_by_key = True
    bytes: ClassVar[int] = 8

    description: str
