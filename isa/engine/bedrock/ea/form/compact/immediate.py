from __future__ import annotations

from typing import ClassVar, Literal, Self

from pydantic import model_validator

from bedrock.ea.form.compact import CompactVariant, IntegerCompactForm


class ImmediateForm(IntegerCompactForm[CompactVariant]):
    """A compact immediate operand; the payload is the value."""

    YIELDS_VALUE: ClassVar[bool] = True

    kind: Literal["immediate"]

    def prefix(self) -> str:
        return "imm"

    def notation(self, variant: CompactVariant, payload: str | None) -> str:
        assert payload is not None
        return payload

    @model_validator(mode="after")
    def _payload(self) -> Self:
        if not self.every_variant_sized():
            raise ValueError("every immediate encoding has the size field")
        return self
