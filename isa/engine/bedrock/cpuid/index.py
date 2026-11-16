from __future__ import annotations

from typing import Self

from pydantic import Field, model_validator

from bedrock.cpuid.field import CpuidField
from bedrock.entity import Entity
from bedrock.layout import LayoutMixin
from bedrock.value_set import ValueRange

MAX_INDEX = 0xFFFF
RESULT_BITS = 64


class CpuidIndex(Entity, LayoutMixin[CpuidField]):
    """One 64-bit result of a leaf. index is a number or, for a dense array of like results, a range.

    Index 0 is the common header every leaf has, so a declared index starts at 1.
    """

    index: int | ValueRange = Field(union_mode="left_to_right")
    description: str

    @model_validator(mode="after")
    def _index_and_width(self) -> Self:
        low, high = (self.index, self.index) if isinstance(self.index, int) else (self.index.start, self.index.end)
        if low < 1 or high > MAX_INDEX:
            raise ValueError(f"index {low}..{high} is outside 1..{MAX_INDEX:#x}")
        if self.layout is None:
            raise ValueError("a CPUID index needs the layout of its result")
        if self.layout.width != RESULT_BITS:
            raise ValueError(f"layout is {self.layout.width} bits; a CPUID result is {RESULT_BITS}")
        return self

    @property
    def low(self) -> int:
        return self.index if isinstance(self.index, int) else self.index.start

    @property
    def high(self) -> int:
        return self.index if isinstance(self.index, int) else self.index.end
