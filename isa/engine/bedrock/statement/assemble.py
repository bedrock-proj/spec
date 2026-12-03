"""The bytes of a line of assembler source, from the encoding that the statement model chooses (Encoding chapter).

Without a length request the encoding is the shortest that takes the line; with one, the shortest extended form
(Assembly Length section). The bytes are the framing with the encoded length and the form's encoding with each field
set, then the payloads in Payload Order (Bit and Byte Order section), then zero padding to the requested length. A
statement in parentheses (the instruction that REPcc repeats) follows as an encoding of its own. A symbol takes the
payload width that the caller gives it, and its payload is zero: a relocation writes the value.
"""

from __future__ import annotations

import struct
from collections.abc import Mapping
from dataclasses import dataclass, field
from types import MappingProxyType

from bedrock.bits import BitPattern
from bedrock.loader.registry import Registry
from bedrock.opcode_space.table import OpcodeSpaceTable
from bedrock.register import Register
from bedrock.statement.encodings import Body, Bound, Encoding, Symbol, templates
from bedrock.statement.line import Hole, ToOperand
from bedrock.statement.parse import FORMATS, read, taking
from bedrock.statement.spelled import EaEncoding

BYTE = 8
NO_WIDTHS: Mapping[str, int] = MappingProxyType({})

# The value that goes into a field or a payload: an integer (a register's field value, a distance), a floating-point
# value, or a symbol whose value a relocation writes.
type Value = int | float | Symbol


@dataclass(frozen=True)
class PayloadField:
    """A payload that the statement names: its notation, its offset in the instruction and its width."""

    name: str
    offset: int
    bits: int


@dataclass(frozen=True)
class Encoded:
    """The bytes of an encoded statement and the payloads it names."""

    data: bytes
    payloads: tuple[PayloadField, ...]


class Assembler:
    """Encodes lines of assembler source with the instructions of a registry. Needs resolved references."""

    def __init__(self, registry: Registry) -> None:
        self.templates = templates(registry)
        self.registers = frozenset(entity.name.upper() for entity in registry.all(Register))
        self.table = registry.one(OpcodeSpaceTable)

    def symbols(self, line: str, address: int = 0) -> frozenset[str]:
        """The terms that an encoding of the line at address reads as symbols. Raises ValueError when the line is not
        an instruction statement.
        """
        found = taking(self.templates, read(line), self.registers, address)
        return frozenset(
            term
            for encoding in found
            for values in encoding.bound
            for value in values
            if isinstance(value, Symbol)
            for term in value.terms
        )

    def assemble(self, line: str, widths: Mapping[str, int] = NO_WIDTHS, address: int = 0) -> Encoded:
        """The encoding of the line at address; widths gives the payload width of each symbol. Raises ValueError when
        no encoding takes the line, when a symbol has no width, or when two encodings are the shortest.
        """
        statement = read(line)
        found = taking(self.templates, statement, self.registers, address, widths)
        if not found:
            missing = sorted(self.symbols(line, address) - set(widths))
            if missing:
                raise ValueError(f"{line!r}: no payload width for {', '.join(missing)}")
            raise ValueError(f"{line!r}: no encoding takes it")
        shortest = [encoding for encoding in found if encoding.length == found[0].length]
        if len(shortest) > 1:
            listed = "; ".join(encoding.describe() for encoding in shortest)
            raise ValueError(f"{line!r}: {len(shortest)} encodings are the shortest: {listed}")
        values = _Values.of(shortest[0], statement.spelling, address)
        data, payloads = self._bytes(shortest[0], values, statement.requested)
        for body in values.bodies:
            following = self.assemble(body, widths, address + len(data))
            payloads += [PayloadField(item.name, item.offset + len(data), item.bits) for item in following.payloads]
            data += following.data
        return Encoded(data, tuple(payloads))

    def _bytes(self, encoding: Encoding, values: _Values, requested: int | None) -> tuple[bytes, list[PayloadField]]:
        """The bytes of the encoding, and the payloads that symbols name."""
        template = encoding.template
        form = template.instruction.forms[template.form]
        space = form.opcode_space.get()
        length = requested if requested is not None else encoding.length
        framing = space.framing
        if self.table.extended(space):
            framing = framing.with_value(self.table.length.field, length - self.table.length.base)
        fields = dict(values.fields)
        owners = [operand.name for operand in form.fields if operand.name in values.eas]
        for owner in owners:
            ea = values.eas[owner]
            inside = values.ea_fields.get(owner, {})
            compact = _filled(ea.compact, {} if ea.descriptor is not None else inside)
            fields[values.letters[owner]] = int(compact, 2)
        data = _big(_filled(framing, {}) + _filled(template.variant.encoding, fields))
        for owner in owners:
            descriptor = values.eas[owner].descriptor
            if descriptor is not None:
                data += _big(_filled(descriptor, values.ea_fields.get(owner, {})))
        named: list[PayloadField] = []
        for owner in owners:
            bits = values.eas[owner].payload
            if bits:
                data += _payload(values.ea_payloads.get(owner, 0), bits, len(data), named)
        for operand in form.payload:
            data += _payload(
                values.payloads.get(operand.name, 0), template.variant.bits[operand.name], len(data), named
            )
        assert len(data) == encoding.length, f"{encoding.describe()}: {len(data)} bytes"
        return data + bytes(length - len(data)), named


@dataclass
class _Values:
    """The values that a line gives one encoding: each field of the form by its letter, each payload of the form by
    its operand's name, the EA encoding of each EA operand with its fields and payload, and the statements that follow.
    """

    letters: Mapping[str, str]
    fields: dict[str, int] = field(default_factory=dict)
    payloads: dict[str, Value] = field(default_factory=dict)
    eas: dict[str, EaEncoding] = field(default_factory=dict)
    ea_fields: dict[str, dict[str, int]] = field(default_factory=dict)
    ea_payloads: dict[str, Value] = field(default_factory=dict)
    bodies: list[str] = field(default_factory=list)

    @classmethod
    def of(cls, encoding: Encoding, spelling: str, address: int) -> _Values:
        template = encoding.template
        form = template.instruction.forms[template.form]
        found = cls({operand.name: letter for letter, operand in form.fields.labelled()})
        for name, value in template.spellings[spelling].items():
            found.operand(name, value)
        for way, bound in zip(encoding.ways, encoding.bound, strict=True):
            found.eas.update({ea.owner: ea for ea in way.eas})
            holes = [part for part in way.parts if isinstance(part, Hole)]
            for hole, value in zip(holes, bound, strict=True):
                found.place(hole, value, address)
        return found

    def operand(self, name: str, value: Value) -> None:
        """The value of a form operand: into its field or its payload."""
        if name in self.letters:
            assert isinstance(value, int), f"{name}: a field holds an integer"
            self.fields[self.letters[name]] = value
        else:
            self.payloads[name] = value

    def place(self, hole: Hole, bound: Bound, address: int) -> None:
        """The value that the line gives the hole, where the hole says it goes."""
        if isinstance(bound, Body):
            self.bodies.append(bound.line)
            return
        into = hole.into
        if into is None:
            return
        value: Value = hole.codes[bound] if isinstance(bound, str) else bound
        if isinstance(value, int) and hole.distance is not None:
            value -= address
        if isinstance(into, ToOperand):
            self.operand(into.name, value)
        elif into.letter is None:
            self.ea_payloads[into.owner] = value
        else:
            assert isinstance(value, int), f"{into.owner}: an EA field holds an integer"
            self.ea_fields.setdefault(into.owner, {})[into.letter] = value


def _filled(pattern: BitPattern, values: Mapping[str, int]) -> str:
    """The bits of the pattern with each field set to its value at the field's width, and reserved bits 0."""
    for letter, value in values.items():
        pattern = pattern.with_value(letter, value % (1 << pattern.run(letter).width))
    assert not pattern.letters, f"{pattern.text}: no value for {sorted(pattern.letters)}"
    return pattern.text.replace("_", "0")


def _big(bits: str) -> bytes:
    """A bit string in instruction-stream order."""
    return int(bits, 2).to_bytes(len(bits) // BYTE, "big")


def _payload(value: Value, bits: int, offset: int, named: list[PayloadField]) -> bytes:
    """A payload of bits bits at offset, little-endian; a symbol's payload is zero and is added to named."""
    if isinstance(value, Symbol):
        named.append(PayloadField(value.text, offset, bits))
        return bytes(bits // BYTE)
    if isinstance(value, float):
        return struct.pack(f"<{FORMATS[bits]}", value)
    return (value % (1 << bits)).to_bytes(bits // BYTE, "little")
