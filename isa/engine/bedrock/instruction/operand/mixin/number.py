from __future__ import annotations

from pydantic import BaseModel


class NumberMixin(BaseModel):
    """The encoded bits of the operand are a number: two's complement when signed, else unsigned."""

    signed: bool

    def value_signed(self) -> bool:
        return self.signed
