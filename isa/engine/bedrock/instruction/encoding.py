"""Form byte-layout, framing, and encoded-length computations (D7, U-111, U-201)."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from bedrock.declaration.error import LoadError
from bedrock.declaration.key.pattern import Pattern
from bedrock.ea.form import Form as EaForm
from bedrock.ea.form.compact import CompactEncoding, CompactForm, EaPayload
from bedrock.ea.form.extended import ExtendedForm
from bedrock.instruction.operand import Operand
from bedrock.instruction.operand.ea import EaOperand
from bedrock.opcode_space import OpcodeSpace, Space
from bedrock.size import BYTE


class VariantLength(BaseModel):
    """Decoded fixed opcode and appended payload byte lengths for one instruction variant."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    opcode_bytes: int = Field(gt=0)
    payload_bytes: int = Field(ge=0)
    total_fixed_bytes: int = Field(gt=0)
    max_total_bytes: int = Field(gt=0)


class FormLengthBounds(BaseModel):
    """Minimum and maximum instruction byte lengths across all variants of a form."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    min_bytes: int = Field(gt=0)
    max_bytes: int = Field(gt=0)
    lengths: tuple[VariantLength, ...] = Field(min_length=1)


def measure_variant(
    opcode_space: OpcodeSpace,
    space: Space,
    encoding: Pattern,
    bits: Mapping[str, int],
    *,
    max_ea_extra_bytes: int = 0,
    where: str,
) -> VariantLength:
    """Compute byte lengths and verify payload alignment against `opcode_space` and `space`."""
    opcode_space.check_encoding(space, encoding, where)
    payload_bits = sum(bits.values())
    if payload_bits % BYTE != 0:
        raise LoadError(f"{where}: payload bit count ({payload_bits}) must be a whole number of bytes")
    opcode_bytes = space.bytes
    payload_bytes = payload_bits // BYTE
    total_fixed = opcode_bytes + payload_bytes
    max_total = total_fixed + max_ea_extra_bytes
    max_allowed = opcode_space.max_length
    if max_total > max_allowed and opcode_space.length is not None and space.framing == opcode_space.header(space):
        raise LoadError(
            f"{where}: maximum encoded length {max_total} bytes exceeds opcode framing max {max_allowed} bytes"
        )
    return VariantLength(
        opcode_bytes=opcode_bytes,
        payload_bytes=payload_bytes,
        total_fixed_bytes=total_fixed,
        max_total_bytes=max_total,
    )


def measure_form(lengths: Iterable[VariantLength]) -> FormLengthBounds:
    """Summarize minimum and maximum byte bounds across a form's measured variants."""
    measured = tuple(lengths)
    if not measured:
        raise ValueError("cannot compute FormLengthBounds for empty variant list")
    return FormLengthBounds(
        min_bytes=min(item.total_fixed_bytes for item in measured),
        max_bytes=max(item.max_total_bytes for item in measured),
        lengths=measured,
    )


def fill_pattern(pattern: Pattern, values: Mapping[str, int]) -> int:
    """Substitute each named field letter into `pattern` and return its big-endian integer bits."""
    current = pattern
    for letter, value in values.items():
        width = current.single_run(letter).width
        current = current.with_value(letter, value % (1 << width))
    if current.letters:
        raise ValueError(f"pattern {pattern.bits!r} still has unfilled fields {sorted(current.letters)}")
    return int(current.bits.replace("_", "0"), 2)


@dataclass(frozen=True)
class Site:
    """Bit slice of an instruction record counted MSB-first from byte 0."""

    start: int
    bits: int
    relative: bool = False

    def byte_offset(self) -> int:
        """Byte offset of the first bit of this site."""
        return self.start // BYTE


@dataclass(frozen=True)
class RecordField:
    """Opcode-space bit field bound to its letter and `Operand`."""

    letter: str
    operand: Operand
    site: Site


@dataclass(frozen=True)
class RecordPayload:
    """Appended form payload operand and its bit width."""

    operand: Operand
    bits: int

    @property
    def name(self) -> str:
        """Architectural placeholder notation (e.g., `imm32s`)."""
        return self.operand.payload_notation(self.bits)

    @property
    def relative(self) -> bool:
        """True when this payload encodes a PC-relative offset."""
        return self.operand.is_relative()


@dataclass(frozen=True)
class EaChoice:
    """Selected compact EA encoding and optional trailing `ExtendedForm` descriptor."""

    form: CompactForm[Any, Any]
    encoding: CompactEncoding[Any, Any]
    extended: ExtendedForm | None = None

    @property
    def written(self) -> EaForm:
        """Form whose syntax writes the operand (`extended` if escape, else `form`)."""
        return self.extended if self.extended is not None else self.form

    @property
    def payload(self) -> EaPayload | None:
        return self.encoding.payload

    @property
    def descriptor_bits(self) -> int:
        return self.extended.encoding.width if self.extended is not None else 0

    @property
    def payload_bits(self) -> int:
        return self.payload.bits if self.payload is not None else 0

    @property
    def payload_name(self) -> str | None:
        return self.form.payload_name(self.payload) if self.payload is not None else None

    @property
    def relative(self) -> bool:
        addr = self.written.memory_address()
        return addr is not None and addr.relative()

    @property
    def bytes(self) -> int:
        """Bytes appended after the opcode space (`descriptor` + `payload`)."""
        return (self.descriptor_bits + self.payload_bits) // BYTE

    def compact_value(self, fields: Mapping[str, int]) -> int:
        """Encode the compact EA selector bits (using `fields` unless escaped)."""
        return fill_pattern(self.encoding.pattern, fields if self.extended is None else {})

    def descriptor_value(self, fields: Mapping[str, int]) -> int | None:
        """Encode the extended descriptor bits, or `None` when not escaped."""
        if self.extended is None:
            return None
        return fill_pattern(self.extended.encoding, fields)


@dataclass(frozen=True)
class PlacedPart:
    """One descriptor or payload part placed after the opcode space in Payload Order."""

    operand: str
    site: Site
    descriptor: bool = False
    name: str | None = None


@dataclass(frozen=True)
class RecordLayout:
    """Ordered descriptors and payloads following the opcode space, plus total required byte length."""

    parts: tuple[PlacedPart, ...]
    length: int


@dataclass(frozen=True)
class InstructionRecord:
    """Encoded record structure of an instruction variant (`space`, `encoding`, `fields`, `payloads`)."""

    space: Space
    encoding: Pattern
    fields: tuple[RecordField, ...]
    payloads: tuple[RecordPayload, ...]

    @property
    def header(self) -> Pattern:
        """The header bits of the record: the framing of its space, then the variant's encoding."""
        return Pattern(self.space.framing.bits + self.encoding.bits)

    @classmethod
    def of(
        cls,
        space: Space,
        encoding: Pattern,
        fields: Iterable[tuple[str, Operand]],
        payloads: Iterable[tuple[Operand, int]],
    ) -> InstructionRecord:
        """Build an `InstructionRecord` placing `fields` after `space.framing` and appending `payloads`."""
        sited: list[RecordField] = []
        for letter, operand in fields:
            if letter in encoding.letters:
                run = encoding.single_run(letter)
                start = space.framing.width + encoding.width - 1 - run.msb
                sited.append(RecordField(letter, operand, Site(start, run.width, operand.is_relative())))
        return cls(
            space=space,
            encoding=encoding,
            fields=tuple(sited),
            payloads=tuple(RecordPayload(operand, bits) for operand, bits in payloads),
        )

    @property
    def base_length(self) -> int:
        """Bytes of the opcode space and form-level payloads (excluding EA additions)."""
        return self.space.bytes + sum(payload.bits for payload in self.payloads) // BYTE

    @property
    def eas(self) -> tuple[RecordField, ...]:
        """EA operand fields in form declaration order."""
        return tuple(item for item in self.fields if isinstance(item.operand, EaOperand))

    def layout(self, eas: Mapping[str, EaChoice]) -> RecordLayout:
        """Compute byte sites for descriptors, EA payloads, and form payloads in Payload Order."""
        position = self.space.bytes * BYTE
        parts: list[PlacedPart] = []
        for found in self.eas:
            bits = eas[found.operand.name].descriptor_bits
            if bits:
                parts.append(PlacedPart(found.operand.name, Site(position, bits), descriptor=True))
                position += bits
        for found in self.eas:
            chosen = eas[found.operand.name]
            if chosen.payload_bits:
                site = Site(position, chosen.payload_bits, chosen.relative)
                parts.append(PlacedPart(found.operand.name, site, name=chosen.payload_name))
                position += chosen.payload_bits
        for payload in self.payloads:
            site = Site(position, payload.bits, payload.relative)
            parts.append(PlacedPart(payload.operand.name, site, name=payload.name))
            position += payload.bits
        return RecordLayout(tuple(parts), position // BYTE)

    def encode(
        self,
        framing: Pattern,
        fields: Mapping[str, int],
        layout: RecordLayout,
        descriptors: Mapping[str, int],
        payloads: Mapping[str, int],
        length: int,
    ) -> bytes:
        """Encode opcode framing, variant fields, descriptors, little-endian payloads, and zero padding."""
        if length < layout.length:
            raise ValueError(f"encoded length {length} is shorter than required {layout.length} bytes")
        opcode = (fill_pattern(framing, {}) << self.encoding.width) | fill_pattern(self.encoding, fields)
        data = opcode.to_bytes(self.space.bytes, "big")
        for part in layout.parts:
            if part.descriptor:
                data += descriptors[part.operand].to_bytes(part.site.bits // BYTE, "big")
            else:
                value = payloads.get(part.operand, 0) % (1 << part.site.bits)
                data += value.to_bytes(part.site.bits // BYTE, "little")
        assert len(data) == layout.length
        return data + bytes(length - len(data))
