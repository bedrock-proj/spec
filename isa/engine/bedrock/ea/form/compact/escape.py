from __future__ import annotations

from typing import Literal

from pydantic import Field

from bedrock.ea.form.compact import CompactVariant, IntegerCompactForm


class EscapeVariant(CompactVariant):
    """An EXT encoding: the extended descriptor bytes that follow it, then its displacement payload."""

    descriptor_bytes: int = Field(gt=0)


class EscapeForm(IntegerCompactForm[EscapeVariant]):
    """The compact EXT escape. An extended form follows it."""

    kind: Literal["escape"]

    def prefix(self) -> str:
        return "disp"

    def notation(self, variant: EscapeVariant, payload: str | None) -> None:
        """An escape has no assembler notation of its own."""
        return None

    def encoding_summary(self, variant: EscapeVariant, payload: str | None) -> str:
        """The descriptor byte count and the displacement."""
        length = f"{variant.descriptor_bytes} byte{'s' if variant.descriptor_bytes > 1 else ''}"
        return f"EXT ({length}, {payload if payload is not None else 'no displacement'})"

    def escape_lengths(self) -> set[int]:
        return {variant.descriptor_bytes for variant in self.variants}
