from __future__ import annotations

from typing import Self

from pydantic import model_validator

from bedrock.bits.field import BitField
from bedrock.bits.layout import LayoutMixin
from bedrock.format import Format
from bedrock.ref import Ref


class FormattedLayoutMixin(LayoutMixin[BitField]):
    """A layout written in place, or the layout of a shared format."""

    format: Ref[Format] | None = None

    @model_validator(mode="after")
    def _format_or_layout(self) -> Self:
        if self.format is not None and self.layout is not None:
            raise ValueError("a declaration takes a format or its own layout, not both")
        return self

    @property
    def bit_layout(self) -> LayoutMixin[BitField]:
        return self.format.get() if self.format is not None else self
