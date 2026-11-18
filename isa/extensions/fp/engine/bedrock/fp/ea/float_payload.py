from __future__ import annotations

from typing import Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from bedrock.fp.float_format import FloatFormat


class FloatPayload(BaseModel):
    """A payload holding the exact interchange encoding of a floating-point value."""

    model_config = ConfigDict(extra="forbid")

    bits: int = Field(gt=0)
    format: FloatFormat

    @model_validator(mode="after")
    def _bits(self) -> Self:
        if self.format.bits != self.bits:
            raise ValueError(f"{self.format} is {self.format.bits} bits, not {self.bits}")
        return self
