"""FEA forms that only the FP extension has: floating-point immediates."""

from __future__ import annotations

from enum import StrEnum
from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from bedrock.ea.form import CompactForm, Variant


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


class FloatImmediateForm(CompactForm):
    """A floating-point immediate (immsf, immdf). Either format converts to the operation format under FSTATUS.RM."""

    kind: Literal["float_immediate"]
    variants: list[Variant[FloatPayload]] = Field(min_length=1)

    @model_validator(mode="after")
    def _payload(self) -> Self:
        if any(variant.payload is None for variant in self.variants):
            raise ValueError("every floating-point immediate encoding has a payload")
        return self
