"""Bit-field Entity placed inside a bit-string `Layout` (D5)."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from pydantic import PrivateAttr

from bedrock.declaration.entity import Entity
from bedrock.declaration.error import LoadError
from bedrock.declaration.key.bit_range import BitRange
from bedrock.declaration.reference import Ref

if TYPE_CHECKING:
    from bedrock.value_table import ValueTable


class Field(Entity):
    """Named contiguous bit slice inside a `Layout` pattern."""

    values: Ref[ValueTable[Any]] | None = None
    _bits: BitRange | None = PrivateAttr(default=None)

    @property
    def is_architectural_name(self) -> bool:
        return True

    @property
    def bits(self) -> BitRange:
        if self._bits is None:
            raise LoadError(f"{type(self).__name__} {self.name!r} has no bound bit range")
        return self._bits

    @property
    def width(self) -> int:
        return self.bits.width

    def bind_bits(self, bits: BitRange) -> None:
        """Bind the inclusive `BitRange` computed from the enclosing `Layout` pattern."""
        self._bits = bits
