from __future__ import annotations

from typing import Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from bedrock.bits import BYTE, BitPattern, FieldRun
from bedrock.bits.key import Pattern
from bedrock.collection import Collection
from bedrock.entity import Entity
from bedrock.errors import LoadError
from bedrock.event import Event
from bedrock.key.name import Name
from bedrock.key.scope import CollectionScope
from bedrock.opcode_space import CLASS, FREE, OpcodeSpace
from bedrock.ref import Ref
from bedrock.unit.scope import OpcodePattern


class LengthField(BaseModel):
    """The field of a framing that encodes the instruction length: field value + base bytes (manual 5.2). An invalid
    field value encodes no length and no encoding matches it; decode raises the table's default_event for it.
    """

    model_config = ConfigDict(extra="forbid")

    field: str = Field(pattern=r"^[A-Za-z]$")
    base: int = Field(gt=0)
    invalid: list[int] = []

    def values(self, width: int) -> list[int]:
        """The field values that encode a length."""
        return [value for value in range(1 << width) if value not in self.invalid]


class OpcodeSpaceTable(Entity):
    """isa/opcode_space.yaml. A space is named by its map key.

    The events decode raises (U-167): default_event for a bit string no encoding matches, an invalid length value
    included; reserved_value_event for a field value outside the values its operand allows or field values whose sum
    a form forbids; unavailable_event when a CPUID bit the form requires is off, operand_relation_event when
    operands an overlap forbids name the same state (U-116), truncated_event when the encoded length cannot hold the
    opcode space and its payloads.

    A space whose framing has no length field is exactly as long as its framing and bits; a framing with the length
    field encodes the instruction length itself.
    """

    spaces: Collection[Name[CollectionScope], OpcodeSpace]
    default_event: Ref[Event]
    reserved_value_event: Ref[Event]
    unavailable_event: Ref[Event]
    operand_relation_event: Ref[Event]
    truncated_event: Ref[Event]
    length: LengthField
    # The class field that follows an extended framing: its values select the opcode space (manual 5.2).
    class_bits: int = Field(gt=0)

    @model_validator(mode="after")
    def _lengths(self) -> Self:
        if not any(self.extended(space) for space in self.spaces):
            raise ValueError(f"length field {self.length.field} is a letter of no framing")
        taken: dict[int, str] = {}
        for space in self.spaces:
            for item in space.classes or ():
                for value in item.values():
                    if value >= 1 << self.class_bits:
                        raise LoadError(f"{space.name}: class value {value} does not fit {self.class_bits} bits")
                    if value in taken:
                        raise LoadError(f"{space.name}: class value {value} also selects {taken[value]}")
                    taken[value] = space.name
            if self.extended(space) and space.bytes > self.max_length:
                raise LoadError(
                    f"{space.name}: {space.bytes} bytes exceed the longest encoded length {self.max_length}"
                )
        return self

    def region(self, space: OpcodeSpace) -> Pattern[OpcodePattern]:
        """The bit strings after the framing that select space: the class field (c) takes the space's class values
        and every other bit any value. A space the framing alone selects takes every bit string.
        """
        if space.classes is None:
            return Pattern(BitPattern.parse(FREE * space.bits))
        values = frozenset(value for item in space.classes for value in item.values())
        bits = CLASS * self.class_bits + FREE * (space.bits - self.class_bits)
        return Pattern(BitPattern.parse(bits), {CLASS: values})

    def check(self, space: OpcodeSpace, encoding: BitPattern, where: str) -> None:
        """The bits of encoding after the framing have the length of space and select only its class values."""
        if space.custom:
            raise LoadError(
                f"{where}: {space.name} is reserved for custom extensions; the standard ISA assigns no encoding"
            )
        if encoding.width != space.bits:
            raise LoadError(
                f"{where}: a {space.name} encoding has {space.bits} bits after the framing ({space.framing.text}), "
                f"not {encoding.width}"
            )
        region = self.region(space)
        for run in region.pattern.runs:
            allowed = region.allowed.get(run.letter)
            outside = sorted(encoding.values_in(run.msb, run.lsb) - allowed) if allowed is not None else []
            if outside:
                raise LoadError(f"{where}: encoding can select class values outside {space.name}: {outside}")

    def extended(self, space: OpcodeSpace) -> bool:
        """The space's framing holds the length field, so the instruction can be longer than the space."""
        return self.length.field in space.framing.letters

    def lengths(self, space: OpcodeSpace) -> frozenset[int]:
        """The encoded lengths that the space's length field gives; none when the framing has no length field."""
        if not self.extended(space):
            return frozenset()
        width = space.framing.run(self.length.field).width
        return frozenset(self.length.base + value for value in self.length.values(width))

    def framing(self, space: OpcodeSpace, length: int) -> BitPattern:
        """The framing of an instruction of length bytes in space: the length field holds the value that encodes
        length, and a framing without the field is the space's own. Raises ValueError when the field gives no such
        length.
        """
        if not self.extended(space):
            return space.framing
        if length not in self.lengths(space):
            raise ValueError(f"the length field of {space.name} gives no length of {length} bytes")
        return space.framing.with_value(self.length.field, length - self.length.base)

    @property
    def length_bits(self) -> int:
        """The leading bits of byte 0 that give the encoded length: through the length field of an extended framing."""
        return BYTE - self.length_run().lsb

    def length_run(self) -> FieldRun:
        """The bits of byte 0 that the length field takes in an extended framing."""
        return next(space.first_byte for space in self.spaces if self.extended(space)).run(self.length.field)

    def header(self, space: OpcodeSpace) -> BitPattern:
        """The header of an instruction in space (Length and Opcode Space section): the framing, the class field (c)
        of a space with class values, then bits of the opcode space (x) to the end of the byte.
        """
        bits = space.framing.text + (CLASS * self.class_bits if space.classes is not None else "")
        return BitPattern.parse(bits + FREE * (-len(bits) % BYTE))

    @property
    def max_length(self) -> int:
        return max((max(self.lengths(space)) for space in self.spaces if self.extended(space)), default=0)
