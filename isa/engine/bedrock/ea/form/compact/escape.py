"""Compact EXT escape EA form (`kind: escape`, D5)."""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from bedrock.ea.form.compact import CompactVariant, IntegerCompactForm


class EscapeVariant(CompactVariant):
    """EXT escape variant specifying extended descriptor byte count."""

    descriptor_bytes: int = Field(gt=0)


class EscapeForm(IntegerCompactForm[EscapeVariant]):
    """Compact EXT escape selecting a trailing `ExtendedForm` descriptor."""

    kind: Literal["escape"]

    def prefix(self) -> str:
        return "disp"

    def notation(self, variant: EscapeVariant, payload: str | None) -> None:
        return None

    def descriptor_bytes(self, variant: EscapeVariant) -> int:
        return variant.descriptor_bytes
