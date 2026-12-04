"""Opcode spaces (manual Table 5-2): the framing before a form's encoding, its length and its class values."""

from __future__ import annotations

from pydantic import Field

from bedrock.bits import BYTE, BitPattern, BitPatternField
from bedrock.collection import NamedByKeyMixin
from bedrock.entity import Entity
from bedrock.value_set import ValueRange

# The letters of OpcodeSpaceTable.region(): the class field and the bits after it.
CLASS = "c"
FREE = "x"


class OpcodeSpace(Entity, NamedByKeyMixin):
    """classes are the values of the class field right after the framing that select this space, or None for a space
    the framing alone selects. custom marks a space reserved for custom extensions: the standard ISA assigns no
    encoding in it.
    """

    description: str
    framing: BitPatternField
    bits: int = Field(gt=0)
    classes: list[ValueRange] | None = Field(default=None, min_length=1)
    custom: bool = False

    @property
    def bytes(self) -> int:
        """The opcode space's own length: its framing and its bits."""
        return (self.framing.width + self.bits) // BYTE

    @property
    def first_byte(self) -> BitPattern:
        """Byte 0 of an instruction in the space: the framing from bit 7, then bits it leaves to the space (x)."""
        return BitPattern.parse(self.framing.text + FREE * (BYTE - self.framing.width))
