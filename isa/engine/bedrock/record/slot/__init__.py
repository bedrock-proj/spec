"""Abstract slot entry placed inside a `Record` (D5)."""

from __future__ import annotations

from typing import Self

from pydantic import BaseModel
from pydantic import Field as PydanticField


class RecordSlot(BaseModel):
    """Abstract base for one entry in a `Record`'s ordered `slots` list."""

    align: int | None = PydanticField(default=None, gt=0)

    def __new__(cls, *args: object, **kwargs: object) -> Self:
        if cls is RecordSlot:
            raise TypeError("RecordSlot is abstract and must be subclassed")
        return super().__new__(cls)


from bedrock.record.slot.packed import PackedSlot  # noqa: E402
from bedrock.record.slot.range import RegisterRangeSlot  # noqa: E402
from bedrock.record.slot.register import RegisterSlot  # noqa: E402
from bedrock.record.slot.word import WordSlot  # noqa: E402

__all__ = ["PackedSlot", "RecordSlot", "RegisterRangeSlot", "RegisterSlot", "WordSlot"]
