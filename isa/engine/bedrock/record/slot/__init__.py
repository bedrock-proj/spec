"""Abstract slot entry placed inside a `Record` (D5)."""

from __future__ import annotations

from abc import ABC

from pydantic import BaseModel
from pydantic import Field as PydanticField


class RecordSlot(BaseModel, ABC):
    """Abstract base for one entry in a `Record`'s ordered `slots` list."""

    align: int | None = PydanticField(default=None, gt=0)


from bedrock.record.slot.packed import PackedSlot  # noqa: E402
from bedrock.record.slot.range import RegisterRangeSlot  # noqa: E402
from bedrock.record.slot.register import RegisterSlot  # noqa: E402
from bedrock.record.slot.word import WordSlot  # noqa: E402

__all__ = ["PackedSlot", "RecordSlot", "RegisterRangeSlot", "RegisterSlot", "WordSlot"]
