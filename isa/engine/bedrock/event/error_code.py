"""Event `ErrorCode` layout declarations (`ERROR_CODE` payload slot, D5)."""

from __future__ import annotations

from typing import Self

from pydantic import model_validator

from bedrock.declaration.entity import Entity
from bedrock.declaration.error import LoadError
from bedrock.layout import LayoutMixin
from bedrock.layout.field import Field


class ErrorCode(Entity, LayoutMixin[Field]):
    """Bit layout for an event's `ERROR_CODE` payload slot."""

    @model_validator(mode="after")
    def _require_layout(self) -> Self:
        if self.layout is None:
            raise ValueError(f"error code {self.name!r} must declare a layout")
        return self

    @property
    def is_architectural_name(self) -> bool:
        return self.identifier is None

    def check_layout(self, word_bits: int) -> None:
        """Verify error code layout width equals `word_bits` and value tables fit their fields."""
        assert self.layout is not None
        if self.layout.width != word_bits:
            raise LoadError(f"{self.path}: error code layout is {self.layout.width} bits, expected {word_bits}")
        self.layout.check_value_tables()
