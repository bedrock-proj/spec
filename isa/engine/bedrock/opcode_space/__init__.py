"""Opcode spaces (manual Table 5-2): the framing before a form's encoding, its length and its class values."""

from __future__ import annotations

from pydantic import Field, PrivateAttr

from bedrock.bits import BYTE, BitPattern, BitPatternField
from bedrock.bits.key import Pattern
from bedrock.collection import NamedByKeyMixin
from bedrock.entity import Entity
from bedrock.errors import LoadError
from bedrock.unit.scope import OpcodePattern
from bedrock.value_set import ValueRange

# The letters of region(): the class field and the bits after it.
CLASS = "c"
FREE = "x"


class OpcodeSpace(Entity, NamedByKeyMixin):
    """classes are the values of the class field right after the framing that select this space, or None for a space
    the framing alone selects. custom marks a space reserved for custom extensions: the standard ISA assigns no
    encoding in it. The table sets the class field width.
    """

    description: str
    framing: BitPatternField
    bits: int = Field(gt=0)
    classes: list[ValueRange] | None = Field(default=None, min_length=1)
    custom: bool = False

    _class_bits: int = PrivateAttr(default=0)

    @property
    def class_bits(self) -> int:
        """The width of the class field; the table sets it."""
        return self._class_bits

    @property
    def bytes(self) -> int:
        """The opcode space's own length: its framing and its bits."""
        return (self.framing.width + self.bits) // BYTE

    @property
    def first_byte(self) -> BitPattern:
        """Byte 0 of an instruction in the space: the framing from bit 7, then bits it leaves to the space (x)."""
        return BitPattern.parse(self.framing.text + FREE * (BYTE - self.framing.width))

    def region(self) -> Pattern[OpcodePattern]:
        """The bit strings after the framing that select this space: the class field (c) takes the space's class
        values and every other bit any value. A space the framing alone selects takes every bit string.
        """
        if self.classes is None:
            return Pattern(BitPattern.parse(FREE * self.bits))
        values = frozenset(value for item in self.classes for value in item.values())
        bits = CLASS * self.class_bits + FREE * (self.bits - self.class_bits)
        return Pattern(BitPattern.parse(bits), {CLASS: values})

    def check(self, encoding: BitPattern, where: str) -> None:
        """The bits after the framing have the space's length and select only the space's class values."""
        if self.custom:
            raise LoadError(
                f"{where}: {self.name} is reserved for custom extensions; the standard ISA assigns no encoding"
            )
        if encoding.width != self.bits:
            raise LoadError(
                f"{where}: a {self.name} encoding has {self.bits} bits after the framing ({self.framing.text}), "
                f"not {encoding.width}"
            )
        region = self.region()
        for run in region.pattern.runs:
            allowed = region.allowed.get(run.letter)
            outside = sorted(encoding.values_in(run.msb, run.lsb) - allowed) if allowed is not None else []
            if outside:
                raise LoadError(f"{where}: encoding can select class values outside {self.name}: {outside}")
