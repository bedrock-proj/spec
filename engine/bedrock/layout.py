from __future__ import annotations

from typing import Self

from pydantic import BaseModel, model_validator

from bedrock.bit_field import BitField
from bedrock.bits import BitPatternField
from bedrock.collection import Collection
from bedrock.key.bit_range import BitRange


class LayoutMixin[F: BitField](BaseModel):
    """A bit layout of named fields of type F; _ marks reserved bits. Without a layout there are no fields."""

    layout: BitPatternField | None = None
    fields: Collection[BitRange, F] = Collection((), ())

    @model_validator(mode="after")
    def _layout_matches_fields(self) -> Self:
        letters = {letter for letter, _ in self.fields.labelled()}
        if self.layout is None:
            if letters:
                raise ValueError("fields need a layout")
            return self
        if letters != self.layout.letters:
            raise ValueError(
                f"layout letters {sorted(self.layout.letters)} do not match field letters {sorted(letters)}"
            )
        if self.layout.fixed_mask:
            raise ValueError("a layout has only field letters and reserved bits")
        labels = [field.name for field in self.fields]
        if len(set(labels)) != len(labels):
            raise ValueError(f"field names repeat: {labels}")
        return self
