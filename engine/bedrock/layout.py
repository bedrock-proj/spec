from __future__ import annotations

from typing import Self

from pydantic import model_validator

from bedrock.bit_field import BitField
from bedrock.bit_fields import BitFieldsMixin
from bedrock.bits import BitPattern, BitPatternField
from bedrock.errors import LoadError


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

    def check_values(self) -> None:
        """Every named value fits its field. Needs resolved references."""
        if self.layout is None:
            return
        for letter, field in self.fields.labelled():
            if field.values is None:
                continue
            table = field.values.get()
            table.check()
            width = self.layout.run(letter).width
            for row in table.rows:
                if row.value >= 1 << width:
                    raise LoadError(f"{row.path}: value {row.value} does not fit {field.path} ({width} bits)")
