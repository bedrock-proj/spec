"""The record of an encoded instruction (Encoding chapter): the opcode space, which holds the framing and the form's
encoding, then the payloads in Payload Order, then padding to the encoded length.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any, Protocol

from bedrock.bits import BYTE, BitPattern
from bedrock.ea.form import EaForm
from bedrock.ea.form.compact import CompactEncoding, CompactForm, EaPayload
from bedrock.ea.form.extended import ExtendedForm
from bedrock.instruction.operand import Operand
from bedrock.instruction.operand.ea import EaOperand
from bedrock.opcode_space import OpcodeSpace


@dataclass(frozen=True)
class Site:
    """Bits of an instruction: start is the first of them, counted in instruction-stream order from bit 7 of byte 0
    (Bit and Byte Order section), and bits is their number. relative: the instruction adds the value they hold to its
    own address.
    """

    start: int
    bits: int
    relative: bool = False

    @property
    def end(self) -> int:
        """The bit after the last one."""
        return self.start + self.bits

    def byte_offset(self) -> int:
        """The byte that holds the first bit."""
        return self.start // BYTE

    def low_bit(self) -> int:
        """The number, in its byte, of the last bit: bit 7 is the first bit of a byte."""
        return BYTE - 1 - (self.end - 1) % BYTE

    def whole_byte(self) -> bool:
        """The site is one aligned byte. A field of the opcode space is a bit string, so a write of whole
        little-endian bytes can write it only then.
        """
        return self.bits == BYTE and self.start % BYTE == 0


@dataclass(frozen=True)
class RecordField:
    """An operand field of the opcode space: its letter in the form's encoding, its operand and its site."""

    letter: str
    operand: Operand
    site: Site


@dataclass(frozen=True)
class Payload:
    """A payload that the fixed bits of the form select: its operand and its width."""

    operand: Operand
    bits: int

    @property
    def name(self) -> str:
        """The notation of the payload: imm32s."""
        return self.operand.notation(self.bits)

    @property
    def relative(self) -> bool:
        """The instruction adds the payload to its own address."""
        return self.operand.relative


class EaParts(Protocol):
    """What the encoding of an EA operand appends after the opcode space: an extended descriptor of descriptor_bits,
    then a payload of payload_bits whose notation is payload_name. 0 bits is none. relative: the instruction adds the
    payload to its own address.
    """

    @property
    def relative(self) -> bool: ...

    @property
    def descriptor_bits(self) -> int: ...

    @property
    def payload_bits(self) -> int: ...

    @property
    def payload_name(self) -> str | None: ...


@dataclass(frozen=True)
class EaChoice:
    """The EA encoding chosen for an EA operand: an encoding of a compact form with its size field set, and the
    extended form whose descriptor follows it when the compact form is the EXT escape.
    """

    form: CompactForm[Any, Any]
    encoding: CompactEncoding[Any, Any]
    extended: ExtendedForm | None = None

    @property
    def written(self) -> EaForm:
        """The form whose notation writes the operand: the extended form after an escape, else the compact form."""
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
        address = self.written.memory_address()
        return address is not None and address.relative()

    @property
    def bytes(self) -> int:
        """The bytes it adds after the opcode space: the descriptor and the payload."""
        return (self.descriptor_bits + self.payload_bits) // BYTE

    def compact_value(self, fields: Mapping[str, int]) -> int:
        """The value of the operand's EA field: the compact encoding, with fields giving its register fields by letter
        unless an extended descriptor holds them.
        """
        return filled(self.encoding.pattern, fields if self.extended is None else {})

    def descriptor_value(self, fields: Mapping[str, int]) -> int | None:
        """The extended descriptor with fields giving its register fields by letter; None without one."""
        return filled(self.extended.encoding, fields) if self.extended is not None else None


@dataclass(frozen=True)
class Placed:
    """A part of the record after the opcode space, at its site: the extended descriptor of an EA operand, which is a
    bit string, or a payload of an EA operand or of the form, which is little-endian and has a notation.
    """

    operand: str
    site: Site
    descriptor: bool = False
    name: str | None = None


@dataclass(frozen=True)
class Layout:
    """The parts after the opcode space in Payload Order, and the required length in bytes."""

    parts: tuple[Placed, ...]
    length: int


@dataclass(frozen=True)
class InstructionRecord:
    """The record of a bit pattern of a form. The opcode space holds the framing of the form's opcode space and the
    pattern's encoding; fields gives the site of each operand field in it, payloads the payloads that the encoding
    selects, in the order that the form declares their operands. What an EA operand appends depends on the EA encoding
    chosen for it; layout places it.
    """

    space: OpcodeSpace
    encoding: BitPattern
    fields: tuple[RecordField, ...]
    payloads: tuple[Payload, ...]

    @classmethod
    def of(
        cls,
        space: OpcodeSpace,
        encoding: BitPattern,
        fields: Iterable[tuple[str, Operand]],
        payloads: Iterable[tuple[Operand, int]],
    ) -> InstructionRecord:
        """The record of encoding in space: fields gives the operand of each field letter, payloads each payload
        operand with its width, in the order that the form declares them. A field of the encoding follows the framing.
        """
        sited: list[RecordField] = []
        for letter, operand in fields:
            if letter in encoding.letters:
                run = encoding.run(letter)
                start = space.framing.width + encoding.width - 1 - run.msb
                sited.append(RecordField(letter, operand, Site(start, run.width, operand.relative)))
        return cls(space, encoding, tuple(sited), tuple(Payload(operand, bits) for operand, bits in payloads))

    @property
    def bits(self) -> str:
        """The opcode space as a bit string in instruction-stream order: the framing, then the encoding."""
        return self.space.framing.text + self.encoding.text

    @property
    def base_length(self) -> int:
        """The bytes of the opcode space and of the form's payloads: the required length when no EA encoding appends
        anything.
        """
        return self.space.bytes + sum(payload.bits for payload in self.payloads) // BYTE

    @property
    def eas(self) -> tuple[RecordField, ...]:
        """The fields of the EA operands, in the order that the form declares them."""
        return tuple(found for found in self.fields if isinstance(found.operand, EaOperand))

    def field(self, operand: Operand) -> RecordField:
        return next(found for found in self.fields if found.operand is operand)

    def field_at(self, position: int) -> RecordField | None:
        """The operand field that holds bit position of the opcode space; None for a fixed or framing bit."""
        return next((found for found in self.fields if found.site.start <= position < found.site.end), None)

    def layout(self, eas: Mapping[str, EaParts]) -> Layout:
        """The parts after the opcode space with eas giving the encoding of each EA operand by its name (Payload Order
        section): each extended descriptor, then each payload that an EA encoding selects, then the form's payloads.
        In each group the parts are in the order that the form declares their operands.
        """
        position = self.space.bytes * BYTE
        parts: list[Placed] = []
        for found in self.eas:
            bits = eas[found.operand.name].descriptor_bits
            if bits:
                parts.append(Placed(found.operand.name, Site(position, bits), descriptor=True))
                position += bits
        for found in self.eas:
            chosen = eas[found.operand.name]
            if chosen.payload_bits:
                site = Site(position, chosen.payload_bits, chosen.relative)
                parts.append(Placed(found.operand.name, site, name=chosen.payload_name))
                position += chosen.payload_bits
        for payload in self.payloads:
            site = Site(position, payload.bits, payload.relative)
            parts.append(Placed(payload.operand.name, site, name=payload.name))
            position += payload.bits
        return Layout(tuple(parts), position // BYTE)

    def encode(
        self,
        framing: BitPattern,
        fields: Mapping[str, int],
        layout: Layout,
        descriptors: Mapping[str, int],
        payloads: Mapping[str, int],
        length: int,
    ) -> bytes:
        """The bytes of the record at the encoded length (Bit and Byte Order section): framing and the encoding with
        each field set, each descriptor as a bit string, each payload little-endian, then zero padding. fields gives
        each field by its letter, an EA field included; descriptors and payloads give the value of each part of layout
        by its operand's name.
        """
        opcode = filled(framing, {}) << self.encoding.width | filled(self.encoding, fields)
        data = opcode.to_bytes(self.space.bytes, "big")
        for part in layout.parts:
            if part.descriptor:
                data += descriptors[part.operand].to_bytes(part.site.bits // BYTE, "big")
            else:
                value = payloads.get(part.operand, 0) % (1 << part.site.bits)
                data += value.to_bytes(part.site.bits // BYTE, "little")
        assert len(data) == layout.length, f"{len(data)} bytes, not {layout.length}"
        return data + bytes(length - len(data))


def filled(pattern: BitPattern, values: Mapping[str, int]) -> int:
    """The bits of the pattern with each field set to its value at the field's width, and reserved bits 0."""
    for letter, value in values.items():
        pattern = pattern.with_value(letter, value % (1 << pattern.run(letter).width))
    assert not pattern.letters, f"{pattern.text}: no value for {sorted(pattern.letters)}"
    return int(pattern.text.replace("_", "0"), 2)
