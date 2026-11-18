from __future__ import annotations

from typing import Literal, Self

from pydantic import model_validator

from bedrock.ea.form.compact import CompactForm, CompactVariant, Payload


class ImmediateForm(CompactForm[CompactVariant[Payload]]):
    """A compact immediate operand; the payload is the value."""

    kind: Literal["immediate"]

    def notation(self, variant: CompactVariant[Payload]) -> str:
        assert variant.payload is not None
        return variant.payload.notation("imm")

    @model_validator(mode="after")
    def _payload(self) -> Self:
        if any(variant.payload is None for variant in self.variants):
            raise ValueError("every immediate encoding has a payload")
        return self
