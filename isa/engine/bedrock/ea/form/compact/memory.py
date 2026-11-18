from __future__ import annotations

from enum import StrEnum
from typing import Literal, Self

from pydantic import model_validator

from bedrock.ea.address import Address
from bedrock.ea.form.compact import CompactForm, CompactVariant, Payload


class PayloadRole(StrEnum):
    DISPLACEMENT = "displacement"
    ABSOLUTE = "absolute"


class MemoryForm(CompactForm[CompactVariant[Payload]]):
    """A compact memory operand. role is what the payload holds: a displacement, or the absolute address."""

    kind: Literal["memory"]
    address: Address
    role: PayloadRole = PayloadRole.DISPLACEMENT

    def notation(self, variant: CompactVariant[Payload]) -> str:
        fields = dict(self.fields.labelled())
        if self.role is PayloadRole.ABSOLUTE:
            assert variant.payload is not None
            return f"[{variant.payload.notation('abs')}]"
        payload = variant.payload.notation("disp") if variant.payload is not None else None
        return self.address.notation(fields, payload)

    @model_validator(mode="after")
    def _address(self) -> Self:
        self.address.check_fields({letter for letter, _ in self.fields.labelled()})
        if self.role is PayloadRole.ABSOLUTE and (self.address.base or self.address.index):
            raise ValueError("an absolute form has no base or index")
        return self
