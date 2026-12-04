from __future__ import annotations

from enum import StrEnum
from typing import Self

from pydantic import BaseModel, ConfigDict, model_validator

from bedrock.bits.field import BitField


class CpuidFieldKind(StrEnum):
    """A predicate is one bit that permits a feature; a number encodes a value in its unit."""

    PREDICATE = "predicate"
    NUMBER = "number"


class NumberRange(BaseModel):
    """The values a number field takes, start through end. Without end, they run to the largest value the field's
    bits hold, which the index that holds the field knows.
    """

    model_config = ConfigDict(extra="forbid")

    start: int
    end: int | None = None

    @model_validator(mode="after")
    def _ordered(self) -> Self:
        if self.end is not None and self.start > self.end:
            raise ValueError(f"range start {self.start} is greater than end {self.end}")
        return self


class CpuidField(BitField):
    """value is the value that this specification fixes for the field; the implementation does not choose it. range
    is the values a number field takes, when they are a range of numbers.
    """

    kind: CpuidFieldKind
    value: int | None = None
    range: NumberRange | None = None
