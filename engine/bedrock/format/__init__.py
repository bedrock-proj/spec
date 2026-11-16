from __future__ import annotations

from typing import Self

from pydantic import model_validator

from bedrock.bit_field import BitField
from bedrock.entity import Entity
from bedrock.layout import LayoutMixin
from bedrock.value_table.owner import ValueTableOwnerMixin


class Format(Entity, LayoutMixin[BitField], ValueTableOwnerMixin):
    """A bit layout that several declarations share. Its fields' paths are <format path>#<name>."""

    description: str

    @model_validator(mode="after")
    def _has_layout(self) -> Self:
        if self.layout is None:
            raise ValueError("a format needs a layout")
        return self
