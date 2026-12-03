from __future__ import annotations

from enum import StrEnum
from typing import Literal, Self

from pydantic import model_validator

from bedrock.ea.address import ADDRESS_BITS, Address
from bedrock.ea.form.compact import CompactVariant, IntegerCompactForm
from bedrock.statement.line import Hole, Part, ToEa, Token
from bedrock.statement.spelled import EaEncoding, EaWriting, Spelled
from bedrock.statement.value import field_integers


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

    def spelled(self, writing: EaWriting) -> list[Spelled]:
        found: list[Spelled] = []
        owner = writing.owner
        for encoding in self.encodings():
            payload = encoding.payload
            values = (
                None
                if payload is None
                else field_integers(payload.bits, payload.signed, ADDRESS_BITS, None, unknown=True)
            )
            if self.role is PayloadRole.ABSOLUTE:
                assert values is not None
                writings: list[tuple[Part, ...]] = [(Token("["), Hole(values, (owner,), into=ToEa(owner)), Token("]"))]
            else:
                writings = self.address.spelled(self.register_fields(), values, writing.scale, owner)
            chosen = EaEncoding(
                owner,
                self.name,
                encoding.pattern,
                payload=0 if payload is None else payload.bits,
                payload_name=None if payload is None else self.payload_name(payload),
            )
            found += [Spelled(parts, chosen) for parts in writings]
        return found

    @model_validator(mode="after")
    def _address(self) -> Self:
        self.address.check_fields(set(self.register_fields()))
        if self.role is PayloadRole.ABSOLUTE:
            if self.address.base or self.address.index:
                raise ValueError("an absolute form has no base or index")
            if not self.every_variant_sized():
                raise ValueError("every absolute encoding has the size field")
        return self
