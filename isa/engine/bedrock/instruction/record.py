"""The record of an encoded instruction (Encoding chapter): the framing and the form's encoding, then the payloads in
Payload Order, then padding to the encoded length.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

from bedrock.bits import BitPattern

BYTE = 8


@dataclass(frozen=True)
class EaChoice:
    """The EA encoding chosen for an EA operand: the EA form named form, its compact encoding with the size field set
    (the EXT escape before an extended form), the extended descriptor, and the payload of payload bits named
    payload_name (0 and None: no payload).
    """

    form: str
    compact: BitPattern
    descriptor: BitPattern | None = None
    payload: int = 0
    payload_name: str | None = None

    @property
    def bytes(self) -> int:
        """The bytes it adds after the opcode space: the descriptor and the payload."""
        return ((self.descriptor.width if self.descriptor is not None else 0) + self.payload) // BYTE


@dataclass(frozen=True)
class EaField:
    """The field letter of an EA operand in the form's encoding and the EA encoding chosen for the operand."""

    letter: str
    operand: str
    choice: EaChoice


@dataclass(frozen=True)
class Descriptor:
    """The extended descriptor of an EA operand and its offset in the record."""

    operand: str
    pattern: BitPattern
    offset: int


@dataclass(frozen=True)
class RecordPayload:
    """A payload of the record: its notation (disp8s, imm32s), the operand whose value it holds (an EA operand for the
    payload its EA encoding selects), its width and its offset in the record.
    """

    name: str
    operand: str
    bits: int
    offset: int


@dataclass(frozen=True)
class InstructionRecord:
    """A form's variant with an EA encoding for each EA operand. encoding is the variant's encoding after the framing;
    descriptors and payloads are in Payload Order with their offsets; length is the required length.
    """

    encoding: BitPattern
    eas: tuple[EaField, ...]
    descriptors: tuple[Descriptor, ...]
    payloads: tuple[RecordPayload, ...]
    length: int

    def encode(
        self,
        framing: BitPattern,
        fields: Mapping[str, int],
        ea_fields: Mapping[str, Mapping[str, int]],
        payloads: Mapping[str, int],
        length: int,
    ) -> bytes:
        """The bytes of the record at the encoded length (Bit and Byte Order section): framing and the encoding with
        each field set, the compact field of an EA operand holding its compact encoding, each descriptor with its
        fields set, each payload little-endian, then zero padding. fields gives each field of the form by its letter,
        ea_fields the fields of each EA operand's form by the operand's name, payloads each payload's value by its
        operand's name.
        """
        set_fields = dict(fields)
        for found in self.eas:
            inside = ea_fields.get(found.operand, {}) if found.choice.descriptor is None else {}
            set_fields[found.letter] = int(_filled(found.choice.compact, inside), 2)
        data = _big(_filled(framing, {}) + _filled(self.encoding, set_fields))
        for descriptor in self.descriptors:
            data += _big(_filled(descriptor.pattern, ea_fields.get(descriptor.operand, {})))
        for payload in self.payloads:
            data += (payloads.get(payload.operand, 0) % (1 << payload.bits)).to_bytes(payload.bits // BYTE, "little")
        assert len(data) == self.length, f"{len(data)} bytes, not {self.length}"
        return data + bytes(length - len(data))


def _filled(pattern: BitPattern, values: Mapping[str, int]) -> str:
    """The bits of the pattern with each field set to its value at the field's width, and reserved bits 0."""
    for letter, value in values.items():
        pattern = pattern.with_value(letter, value % (1 << pattern.run(letter).width))
    assert not pattern.letters, f"{pattern.text}: no value for {sorted(pattern.letters)}"
    return pattern.text.replace("_", "0")


def _big(bits: str) -> bytes:
    """A bit string in instruction-stream order: bit 7 of byte 0 first."""
    return int(bits, 2).to_bytes(len(bits) // BYTE, "big")
