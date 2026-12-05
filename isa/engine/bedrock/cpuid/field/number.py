"""CPUID numeric field (`kind: number`, D5)."""

from __future__ import annotations

from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, model_validator
from pydantic import Field as PydanticField

from bedrock.declaration.range import Range
from bedrock.layout.field import Field


class NumberRange(BaseModel):
    """Declared numeric bounds `[start, end]` where omitted `end` extends to field bit-width max."""

    model_config = ConfigDict(extra="forbid")

    start: int = PydanticField(ge=0)
    end: int | None = None

    @model_validator(mode="after")
    def _ordered(self) -> Self:
        if self.end is not None and self.start > self.end:
            raise ValueError(f"range start {self.start} exceeds end {self.end}")
        return self

    def resolve(self, max_value: int) -> Range:
        """Return concrete inclusive `Range` resolved against `max_value`."""
        return Range(start=self.start, end=max_value if self.end is None else self.end)


class NumberField(Field):
    """Multi-bit CPUID numeric field with optional fixed value or value range."""

    kind: Literal["number"] = "number"
    value: int | None = None
    range: NumberRange | None = None
