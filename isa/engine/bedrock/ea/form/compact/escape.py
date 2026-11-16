from __future__ import annotations

from typing import Literal

from pydantic import Field

from bedrock.ea.form.compact import CompactForm, CompactVariant, Payload


class EscapeVariant(CompactVariant[Payload]):
    """An EXT encoding: the extended descriptor bytes that follow it, then its displacement payload."""

    descriptor_bytes: int = Field(gt=0)


class EscapeForm(CompactForm[EscapeVariant]):
    """The compact EXT escape. An extended form follows it."""

    kind: Literal["escape"]

    def escape_lengths(self) -> set[int]:
        return {variant.descriptor_bytes for variant in self.variants}
