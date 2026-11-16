from __future__ import annotations

from enum import StrEnum
from typing import Self

from pydantic import BaseModel, ConfigDict, Field, model_validator


class FloatFormat(StrEnum):
    """IEEE 754 interchange formats."""

    BINARY32 = "binary32"
    BINARY64 = "binary64"


FLOAT_BITS = {FloatFormat.BINARY32: 32, FloatFormat.BINARY64: 64}


class FloatPayload(BaseModel):
    """A payload holding the exact interchange encoding of a floating-point value."""

    model_config = ConfigDict(extra="forbid")

    bits: int = Field(gt=0)
    format: FloatFormat

    @model_validator(mode="after")
    def _bits(self) -> Self:
        if FLOAT_BITS[self.format] != self.bits:
            raise ValueError(f"{self.format} is {FLOAT_BITS[self.format]} bits, not {self.bits}")
        return self
