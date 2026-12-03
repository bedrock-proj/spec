from __future__ import annotations

from typing import Self

from pydantic import model_validator

from bedrock.bits.field import BitField
from bedrock.bits.layout import LayoutMixin
from bedrock.entity import Entity
from bedrock.value_table.owner import ValueTableOwnerMixin

ERROR_CODE_BITS = 64


class ErrorCode(Entity, LayoutMixin[BitField], ValueTableOwnerMixin):
    """The ERROR_CODE payload slot of the events that use it; _ marks bits that are zero."""

    description: str

    @model_validator(mode="after")
    def _width(self) -> Self:
        if self.layout is None or self.layout.width != ERROR_CODE_BITS:
            raise ValueError(f"an error code has a {ERROR_CODE_BITS}-bit layout")
        return self
