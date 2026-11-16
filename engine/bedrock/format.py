from __future__ import annotations

from typing import Self

from pydantic import model_validator

from bedrock.bit_field import BitField
from bedrock.entity import Entity
from bedrock.layout import LayoutMixin
from bedrock.ref import Ref


class Format(Entity, LayoutMixin[BitField]):
    """A bit layout that several declarations share. Its fields' paths are <format path>#<name>."""

    description: str

    @model_validator(mode="after")
    def _has_layout(self) -> Self:
        if self.layout is None:
            raise ValueError("a format needs a layout")
        return self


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
