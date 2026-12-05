"""Compact immediate EA form (`kind: immediate`, D5)."""

from __future__ import annotations

from typing import ClassVar, Literal, Self

from pydantic import model_validator

from bedrock.ea.form.compact import CompactVariant, IntegerCompactForm


class ImmediateForm(IntegerCompactForm[CompactVariant]):
    """Compact immediate value operand (`imm(d)`)."""

    YIELDS_VALUE: ClassVar[bool] = True

    kind: Literal["immediate"]

    @model_validator(mode="after")
    def _require_size_in_all_variants(self) -> Self:
        if not self.every_variant_sized():
            raise ValueError(f"immediate form {self.name!r} requires a size field in every variant")
        return self

    def prefix(self) -> str:
        return "imm"

    def notation(self, variant: CompactVariant, payload: str | None) -> str:
        assert payload is not None
        return payload
