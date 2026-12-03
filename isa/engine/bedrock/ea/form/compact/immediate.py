from __future__ import annotations

from typing import ClassVar, Literal, Self

from pydantic import model_validator

from bedrock.ea.form.compact import CompactVariant, IntegerCompactForm
from bedrock.errors import LoadError
from bedrock.statement.line import Hole, ToEa
from bedrock.statement.spelled import EaEncoding, EaWriting, Spelled
from bedrock.statement.value import field_integers


class ImmediateForm(IntegerCompactForm[CompactVariant]):
    """A compact immediate operand; the payload is the value."""

    YIELDS_VALUE: ClassVar[bool] = True

    kind: Literal["immediate"]

    def prefix(self) -> str:
        return "imm"

    def notation(self, variant: CompactVariant, payload: str | None) -> str:
        assert payload is not None
        return payload

    def spelled(self, writing: EaWriting) -> list[Spelled]:
        """An expression at the width of the operand's value."""
        if not isinstance(writing.width, int):
            raise LoadError(f"{writing.owner} has no fixed width for an immediate of {self.path}")
        found: list[Spelled] = []
        for encoding in self.encodings():
            payload = encoding.payload
            assert payload is not None
            values = field_integers(payload.bits, payload.signed, writing.width, None, unknown=True)
            owner = writing.owner
            chosen = EaEncoding(
                owner, self.name, encoding.pattern, payload=payload.bits, payload_name=self.payload_name(payload)
            )
            found.append(Spelled((Hole(values, (owner,), into=ToEa(owner)),), chosen))
        return found

    @model_validator(mode="after")
    def _payload(self) -> Self:
        if not self.every_variant_sized():
            raise ValueError("every immediate encoding has the size field")
        return self
