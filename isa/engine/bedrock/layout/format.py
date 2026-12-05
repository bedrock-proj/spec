"""Shared bit-layout Format declarations (D5)."""

from __future__ import annotations

from typing import Self

from pydantic import model_validator

from bedrock.declaration.entity import Entity
from bedrock.layout import LayoutMixin
from bedrock.layout.field import Field


class Format(Entity, LayoutMixin[Field]):
    """Reusable named bit layout shared across registers and control registers (U-069)."""

    control_register_prose: tuple[str, ...] = ()

    @model_validator(mode="after")
    def _require_layout(self) -> Self:
        if self.layout is None:
            raise ValueError(f"format {self.name!r} must declare a layout")
        return self

    @property
    def is_architectural_name(self) -> bool:
        return self.identifier is None
