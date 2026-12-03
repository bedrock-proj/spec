from __future__ import annotations

from typing import Self

from pydantic import model_validator

from bedrock.bits import BitPattern, BitPatternField
from bedrock.bits.field import BitField
from bedrock.bits.fields import BitFieldsMixin


class LayoutMixin[F: BitField](BitFieldsMixin[F]):
    """A bit layout of named fields of type F; _ marks reserved bits. Without a layout there are no fields."""

    layout: BitPatternField | None = None

    def bit_patterns(self) -> list[BitPattern]:
        return [self.layout] if self.layout is not None else []

    @model_validator(mode="after")
    def _layout_only(self) -> Self:
        if self.layout is None and len(self.fields):
            raise ValueError("fields need a layout")
        if self.layout is not None and self.layout.fixed_mask:
            raise ValueError("a layout has only field letters and reserved bits")
        return self
