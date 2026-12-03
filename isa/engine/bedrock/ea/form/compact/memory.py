from __future__ import annotations

from enum import StrEnum
from typing import Literal, Self

from pydantic import model_validator

from bedrock.ea.address import Address
from bedrock.ea.form.compact import CompactVariant, IntegerCompactForm


class PayloadRole(StrEnum):
    DISPLACEMENT = "displacement"
    ABSOLUTE = "absolute"


class MemoryForm(IntegerCompactForm[CompactVariant]):
    """A compact memory operand. role is what the payload holds: a displacement, or the absolute address."""

    kind: Literal["memory"]
    address: Address
    role: PayloadRole = PayloadRole.DISPLACEMENT

    def memory_address(self) -> Address:
        return self.address

    def prefix(self) -> str:
        return "abs" if self.role is PayloadRole.ABSOLUTE else "disp"

    def notation(self, variant: CompactVariant, payload: str | None) -> str:
        if self.role is PayloadRole.ABSOLUTE:
            return f"[{payload}]"
        return self.address.notation(self.register_fields(), payload)

    @model_validator(mode="after")
    def _address(self) -> Self:
        self.address.check_fields(set(self.register_fields()))
        if self.role is PayloadRole.ABSOLUTE:
            if self.address.base or self.address.index:
                raise ValueError("an absolute form has no base or index")
            if not self.every_variant_sized():
                raise ValueError("every absolute encoding has the size field")
        return self
