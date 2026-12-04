from __future__ import annotations

from typing import Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from bedrock.bits import BYTE, BitPattern, FieldRun
from bedrock.collection import Collection
from bedrock.entity import Entity
from bedrock.errors import LoadError
from bedrock.event import Event
from bedrock.key.name import Name
from bedrock.key.scope import CollectionScope
from bedrock.opcode_space import CLASS, FREE, OpcodeSpace
from bedrock.ref import Ref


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
        taken: dict[int, str] = {}
        for space in self.spaces:
            space._class_bits = self.class_bits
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
