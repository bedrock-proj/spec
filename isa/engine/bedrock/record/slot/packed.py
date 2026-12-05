"""Byte-aligned bit-packed slot inside a `Record` (D5)."""

from __future__ import annotations

from typing import Self

from pydantic import model_validator

from bedrock.declaration.entity import Entity
from bedrock.layout import LayoutMixin
from bedrock.record.field import RecordField
from bedrock.record.slot import RecordSlot
from bedrock.size import BYTE


class PackedSlot[F: RecordField](RecordSlot, Entity, LayoutMixin[F]):
    """Bit-packed slot whose fields are subclasses of `RecordField`."""

    @model_validator(mode="after")
    def _require_byte_aligned_layout(self) -> Self:
        if self.layout is None:
            raise ValueError(f"packed slot {self.name!r} must declare a layout")
        if self.layout.width % BYTE != 0:
            raise ValueError(f"packed slot {self.name!r} has width {self.layout.width}, expected a multiple of {BYTE}")
        return self

    @property
    def is_architectural_name(self) -> bool:
        return True

    @property
    def bytes(self) -> int:
        assert self.layout is not None
        return self.layout.width // BYTE
