"""Instruction framing, opcode spaces, and length-field validation (`opcode_space.yaml`, D5)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Self

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from bedrock.declaration.collection import Collection, collection_from_mapping, empty_collection
from bedrock.declaration.entity import Entity
from bedrock.declaration.error import LoadError
from bedrock.declaration.key import BitRange, Name, Pattern
from bedrock.declaration.range import Range
from bedrock.declaration.reference import Ref
from bedrock.declaration.specification import Spec
from bedrock.event import Event
from bedrock.size import BYTE

CLASS = "c"
FREE = "x"
HEADER_CLASS = "C"
HEADER_FREE = "E"
ROW_BYTES = 8


@dataclass(frozen=True)
class ByteSegment:
    """Contiguous bits within an instruction byte or field: fixed `'0'/'1'` literal or field letter."""

    label: str
    width: int
    fixed: bool


def bit_segments(bits: str) -> tuple[ByteSegment, ...]:
    """Split a pattern bit string into contiguous runs of fixed bits or field letters."""
    segments: list[ByteSegment] = []
    for char in bits:
        fixed = char in ("0", "1")
        last = segments[-1] if segments else None
        if last is not None and last.fixed == fixed and (fixed or last.label == char):
            segments[-1] = ByteSegment(last.label + char if fixed else last.label, last.width + 1, fixed)
        else:
            segments.append(ByteSegment(char, 1, fixed))
    return tuple(segments)


def byte_segments(bits: str) -> tuple[tuple[ByteSegment, ...], ...]:
    """Split a byte-aligned bit string into MSB-first bytes of `ByteSegment` runs."""
    if len(bits) % BYTE:
        raise ValueError(f"bit string of {len(bits)} bits is not whole bytes")
    return tuple(bit_segments(bits[start : start + BYTE]) for start in range(0, len(bits), BYTE))


def byte_rows(bits: str, row_bytes: int = ROW_BYTES) -> tuple[tuple[int, tuple[tuple[ByteSegment, ...], ...]], ...]:
    """Chunk `byte_segments(bits)` into rows of at most `row_bytes` paired with the starting byte index."""
    all_bytes = byte_segments(bits)
    return tuple((start, all_bytes[start : start + row_bytes]) for start in range(0, len(all_bytes), row_bytes))


class LengthField(BaseModel):
    """Framing bit-field encoding total instruction length (`field_value + base` bytes)."""

    model_config = ConfigDict(extra="forbid")

    field: str = Field(pattern=r"^[A-Za-z]$")
    base: int = Field(gt=0)
    invalid: tuple[int, ...] = ()

    def values(self, width: int) -> tuple[int, ...]:
        """Return valid raw field values that encode an instruction length."""
        return tuple(value for value in range(1 << width) if value not in self.invalid)


class Space(Entity):
    """One named opcode space with bit framing, payload bit width, and optional class ranges."""

    framing: Pattern
    bits: int = Field(gt=0)
    classes: tuple[Range, ...] | None = Field(default=None, min_length=1)
    custom: bool = False

    @field_validator("framing", mode="before")
    @classmethod
    def _parse_framing(cls, raw: object) -> Pattern:
        if isinstance(raw, Pattern):
            return raw
        if isinstance(raw, str):
            return Pattern(raw)
        raise ValueError(f"framing must be a pattern string, got {type(raw).__name__}")

    @model_validator(mode="after")
    def _byte_aligned(self) -> Self:
        if self.framing.width > BYTE:
            raise ValueError(f"{self.name}: framing width {self.framing.width} exceeds {BYTE} bits")
        if (self.framing.width + self.bits) % BYTE != 0:
            raise ValueError(f"{self.name}: framing ({self.framing.width}) + bits ({self.bits}) is not byte-aligned")
        return self

    @property
    def is_architectural_name(self) -> bool:
        return True

    @property
    def bytes(self) -> int:
        """Minimum byte length consumed by framing and opcode-space bits."""
        return (self.framing.width + self.bits) // BYTE

    @property
    def first_byte(self) -> Pattern:
        """MSB-first bit pattern of byte 0 for an instruction in this space."""
        return Pattern(self.framing.bits + FREE * (BYTE - self.framing.width))


class OpcodeSpace(Entity):
    """Top-level `opcode_space.yaml` declaration governing decode framing and events (D5)."""

    spaces: Collection[Name, Space] = Field(default_factory=lambda: empty_collection("spaces", Space))
    default_event: Ref[Event]
    reserved_value_event: Ref[Event]
    unavailable_event: Ref[Event]
    operand_relation_event: Ref[Event]
    truncated_event: Ref[Event]
    length: LengthField
    class_bits: int = Field(gt=0)

    @field_validator("spaces", mode="before")
    @classmethod
    def _coerce_spaces(cls, raw: object) -> Collection[Name, Space]:
        return collection_from_mapping(
            raw,
            section="spaces",
            element_type=Space,
            source_file="opcode_space.yaml",
        )

    @model_validator(mode="after")
    def _validate_spaces(self) -> Self:
        if not any(self.extended(space) for space in self.spaces):
            raise ValueError(f"length field {self.length.field!r} does not appear in any space framing")
        taken: dict[int, str] = {}
        class_limit = 1 << self.class_bits
        for space in self.spaces:
            if space.classes is not None:
                if space.bits < self.class_bits:
                    raise ValueError(f"{space.identity}: {space.bits} bits fewer than class_bits {self.class_bits}")
                for item in space.classes:
                    for value in item.expand():
                        if value < 0 or value >= class_limit:
                            raise ValueError(
                                f"{space.identity}: class value {value} does not fit {self.class_bits} bits"
                            )
                        if value in taken:
                            raise ValueError(f"{space.identity}: class value {value} also selects {taken[value]}")
                        taken[value] = space.identity
            if self.extended(space) and space.bytes > self.max_length:
                raise ValueError(
                    f"{space.identity}: {space.bytes} bytes exceeds maximum encoded length {self.max_length}"
                )
        return self

    @property
    def is_architectural_name(self) -> bool:
        return self.identifier is None

    def register_spaces(self, spec: Spec) -> None:
        """Bind and register each named `Space` under `#<identity>`."""
        for space in self.spaces:
            space.bind_location(self.path.member(space.identity), self.source_file, self.owner_path)
            spec.register(space)

    def extended(self, space: Space) -> bool:
        """Return True when `space`'s framing includes the length field."""
        return self.length.field in space.framing.letters

    def lengths(self, space: Space) -> frozenset[int]:
        """Return valid encoded byte lengths for `space` (empty if unextended)."""
        if not self.extended(space):
            return frozenset()
        width = space.framing.single_run(self.length.field).width
        return frozenset(self.length.base + value for value in self.length.values(width))

    def framing(self, space: Space, length: int) -> Pattern:
        """Return `space` framing bits concrete for an instruction of `length` bytes."""
        if not self.extended(space):
            return space.framing
        if length not in self.lengths(space):
            raise ValueError(f"{space.identity}: length {length} bytes is invalid for {self.length.field!r}")
        return space.framing.with_value(self.length.field, length - self.length.base)

    def length_run(self) -> BitRange:
        """Return the bit range of byte 0 occupied by the length field in an extended space."""
        for space in self.spaces:
            if self.extended(space):
                return space.first_byte.single_run(self.length.field)
        raise LoadError(f"{self.path}: no space uses length field {self.length.field!r}")

    @property
    def length_bits(self) -> int:
        """Number of leading byte-0 bits determining encoded instruction length."""
        return BYTE - self.length_run().lsb

    @property
    def max_length(self) -> int:
        """Maximum instruction byte length encodable by any extended space."""
        return max((max(self.lengths(space)) for space in self.spaces if self.extended(space)), default=0)

    def header(self, space: Space) -> Pattern:
        """Return MSB-first header pattern covering framing, class bits (if any), to byte boundary."""
        bits = space.framing.bits + (CLASS * self.class_bits if space.classes is not None else "")
        return Pattern(bits + FREE * (-len(bits) % BYTE))

    def class_values(self, space: Space) -> frozenset[int]:
        """Return the set of class field values selecting `space`."""
        if space.classes is None:
            return frozenset()
        return frozenset(value for item in space.classes for value in item.expand())

    def check_encoding(self, space: Space, encoding: Pattern, where: str) -> None:
        """Verify `encoding` matches `space`'s bit width and class restrictions (and is not custom)."""
        if space.custom:
            raise LoadError(f"{where}: {space.identity} is reserved for custom extensions")
        if encoding.width != space.bits:
            raise LoadError(f"{where}: {space.identity} encoding must be {space.bits} bits, got {encoding.width}")
        if space.classes is not None:
            class_range = BitRange(msb=space.bits - 1, lsb=space.bits - self.class_bits)
            outside = sorted(encoding.values_in(class_range) - self.class_values(space))
            if outside:
                raise LoadError(f"{where}: encoding matches class values outside {space.identity}: {outside}")

    def framing_spaces(self) -> tuple[Space, ...]:
        """Return the first `Space` sharing each unique `framing.bits` in declaration order."""
        seen: dict[str, Space] = {}
        for space in self.spaces:
            seen.setdefault(space.framing.bits, space)
        return tuple(seen.values())

    def length_rows(self) -> tuple[tuple[str, int | None], ...]:
        """Return `(byte0_prefix_pattern, byte_length_or_None_if_invalid)` across byte-0 length framings."""
        rows: list[tuple[str, int | None]] = []
        for space in self.framing_spaces():
            framing = space.framing.bits
            if not self.extended(space):
                rows.append((framing + FREE * (self.length_bits - len(framing)), space.bytes))
                continue
            width = space.framing.single_run(self.length.field).width
            prefix = framing.replace(self.length.field, "")
            for value in range(1 << width):
                length = None if value in self.length.invalid else self.length.base + value
                rows.append((prefix + format(value, f"0{width}b"), length))
        return tuple(rows)

    def header_rows(self) -> tuple[tuple[str, tuple[tuple[ByteSegment, ...], ...]], ...]:
        """Return `(framing_label, byte_segments)` for each distinct framing header."""
        rows: list[tuple[str, tuple[tuple[ByteSegment, ...], ...]]] = []
        for space in self.framing_spaces():
            bits = self.header(space).bits.replace(CLASS, HEADER_CLASS).replace(FREE, HEADER_FREE)
            label = "extended" if self.extended(space) else space.identity.lower()
            rows.append((label, byte_segments(bits)))
        return tuple(rows)

    def class_bit_ranges(self) -> tuple[tuple[int, int, int], ...]:
        """Return `(byte_index, msb, lsb)` spans describing where the `CLASS` field lies."""
        extended = next(space for space in self.spaces if space.classes is not None)
        header = self.header(extended)
        run = header.single_run(CLASS)
        position = header.width - 1 - run.msb
        end = position + run.width
        parts: list[tuple[int, int, int]] = []
        while position < end:
            byte_idx, high = divmod(position, BYTE)
            taken = min(BYTE - high, end - position)
            msb, lsb = BYTE - 1 - high, BYTE - high - taken
            parts.append((byte_idx, msb, lsb))
            position += taken
        return tuple(parts)

    def min_bytes(self) -> int:
        return min(space.bytes for space in self.spaces)

    def max_bytes(self) -> int:
        return max(space.bytes for space in self.spaces)

    def shortest_extended_bytes(self) -> int:
        return min(space.bytes for space in self.spaces if self.extended(space))
