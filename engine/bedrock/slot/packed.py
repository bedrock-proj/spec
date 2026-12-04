from __future__ import annotations

from typing import ClassVar, Self

from pydantic import model_validator

from bedrock.bits import BYTE
from bedrock.bits.field import BitField
from bedrock.bits.layout import LayoutMixin
from bedrock.entity import Entity
from bedrock.slot import SLOT_BYTES


class PackedSlot[F: BitField](Entity, LayoutMixin[F]):
    """One 64-bit slot whose bits hold several fields of type F; _ marks bits that are zero."""

    bytes: ClassVar[int] = SLOT_BYTES

    @model_validator(mode="after")
    def _width(self) -> Self:
        if self.layout is None or self.layout.width != self.bytes * BYTE:
            raise ValueError(f"a packed slot has a {self.bytes * BYTE}-bit layout")
        return self
