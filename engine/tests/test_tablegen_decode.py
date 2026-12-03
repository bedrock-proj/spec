"""The two decoders made from the same declarations read each encoding alike (U-172, design D7).

The encodings come from the declarations: the bit pattern of each form variant with its fields filled in, the forms of
the profile of each EA operand, and payloads of each declared width, laid out as the Encoding chapter gives (Instruction
Record, Payload Order, Bit and Byte Order). The decode of the Sail model and the disassembler of the LLVM build that
BEDROCK_LLVM_BUILD names (llvm-mc --disassemble -show-inst) read the same bytes. Each result becomes one shape, the
instruction, the form, the value of each operand and the encoded length, or a rejection, and the two must be equal.
Neither decoder gives an expected value; the declarations give the encodings, and the decoders are compared with each
other.

Coverage. Each decoder reads a field from its own run of header bits (Bit and Byte Order section), and only the EA
field selects what follows the header, so the value of one field does not change how another field is read. Each
field therefore goes through its values while the other fields hold a baseline value that the declaration allows, one
field at a time. The product of every field's values (ADD <ea>, Rn has 4 * 16 * 128 combinations before its payloads)
would multiply the cases without reading any field another way. The fields
that LLVM splits into records, the size field and a table field in the mnemonic (design D3), and the instruction after
the instruction, which decides whether the repeat takes it, go through their combinations, since each combination is a
record of its own. A field of at most 8 bits takes every value, the values that the declaration does not allow
included; a wider field and a payload take 0, both ends of the signed and the unsigned range and one value between. An
EA field takes every compact value, every extended form after every escape of its descriptor length, every value of
each register field of an extended form, every one-byte descriptor, a sample of the two-byte descriptors that no form
matches, and every payload value of every compact encoding with a payload. An extended framing also takes a padded
length, a length one byte short of the required length, a length shorter than the opcode space and each invalid value
of the length field.
"""

from __future__ import annotations

import itertools
import os
import random
import re
import subprocess
from collections.abc import Callable, Iterator
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest
from ruamel.yaml import YAML
from unlisted_instructions import DECLARATION, instruction_directories
from unlisted_instructions import listed as listed_members

from bedrock.bits import BitPattern
from bedrock.ea.form import EaForm
from bedrock.ea.form.compact import CompactEncoding, CompactForm
from bedrock.ea.form.compact.escape import EscapeForm
from bedrock.ea.form.extended import ExtendedForm
from bedrock.ea.profile import EaProfile
from bedrock.instruction import Instruction
from bedrock.instruction.form import Form, FormVariant
from bedrock.instruction.operand import Operand
from bedrock.instruction.operand.ea import EaOperand
from bedrock.instruction.operand.fixed_size import FixedSizeOperand
from bedrock.instruction.operand.group.register_pair import RegisterPairOperand
from bedrock.instruction.operand.next_instruction import NextInstructionOperand
from bedrock.instruction.operand.size import SizeOperand
from bedrock.instruction.operand.table import TableOperand
from bedrock.isa import IsaSpec
from bedrock.opcode_space.table import OpcodeSpaceTable
from bedrock.sail import cpuid

pytestmark = pytest.mark.llvm

LLVM_BUILD = "BEDROCK_LLVM_BUILD"
# The instructions that the list files name, which the comparison covers (spec toolchain/decode-agreement).
LISTED = sorted(
    YAML(typ="safe").load(member / DECLARATION)["name"]
    for directory, member in instruction_directories(Path(__file__).resolve().parents[2] / "isa")
    if member.name in listed_members(directory)
)
# The value between the ends of a payload or a wide field, cut to its width.
OTHER = 0x0123456789ABCDEF
# A padding byte: the processor ignores it (Instruction Record section).
PADDING = 0xA5
# The unassigned opcode values of each opcode space, and the two-byte descriptors that no form matches, in the sample.
SAMPLES = 16
SEED = 172
MASK = (1 << 64) - 1
# A field this wide or narrower takes every value.
WHOLE_FIELD_BITS = 8
# The MCInst operands of an EA operand: the EA encoding row, the descriptor row or -1, segment, base, index, value.
EA_SUB_OPERANDS = 6


# What a decoder read.


@dataclass(frozen=True)
class EaRead:
    profile: str
    form: str
    segment: str | None
    base: str | None
    base_update: str
    index: str | None
    index_update: str
    payload: int
    payload_bits: int


@dataclass(frozen=True)
class Read:
    """An instruction that a decoder read. A body (the instruction after a repeat) has length 0; the length of the
    instruction that holds it counts both.
    """

    instruction: str
    form: int
    operands: tuple[tuple[str, object], ...]
    length: int


# None is a rejection; a string is a result that the declarations do not explain.
Result = Read | str | None


@dataclass(frozen=True)
class Case:
    covers: str
    data: bytes
    body: bytes = b""
    # The instruction and form that both decoders must read, for an encoding whose every value the declaration allows.
    form: tuple[str, int] | None = None
    # Both decoders must reject it: no form matches its opcode value.
    unassigned: bool = False

    @property
    def stream(self) -> bytes:
        return self.data + self.body


# The encodings.


def _boundaries(bits: int) -> list[int]:
    """0, both ends of the signed and the unsigned range of bits bits, and one value between."""
    top = 1 << (bits - 1)
    return sorted({0, top, top - 1, (1 << bits) - 1, OTHER & ((1 << bits) - 1)})


def _domain(bits: int) -> list[int]:
    return list(range(1 << bits)) if bits <= WHOLE_FIELD_BITS else _boundaries(bits)


def _little(value: int, bits: int) -> bytes:
    return value.to_bytes(bits // 8, "little") if bits else b""


def _fill(pattern: BitPattern, values: dict[str, int]) -> int:
    """The value of pattern with each letter set to its value."""
    filled = pattern.fixed_value
    for run in pattern.runs:
        filled |= values[run.letter] << run.lsb
    return filled


def _allowed(subject: Any, letter: str, width: int, where: str) -> list[int]:
    """The values of a field that the declaration allows: its value constraint and, for a register field, the values
    that select registers of the group.
    """
    found = subject.field_values(letter, width, where) if hasattr(subject, "field_values") else None
    values = list(range(1 << width)) if found is None else sorted(found)
    group = getattr(subject, "group", None)
    if group is not None:
        per_value = getattr(subject, "per_value", 1)
        encodings = {register.encoding for register in group.get().members if register.encoding is not None}
        values = [value for value in values if all(value * per_value + k in encodings for k in range(per_value))]
    return values


def _middle(values: list[int]) -> int:
    return values[len(values) // 2]


@dataclass(frozen=True)
class EaChoice:
    compact: int
    descriptor: bytes = b""
    payload: bytes = b""
    covers: str = ""


class Profile:
    """The encodings of an EA profile's forms."""

    def __init__(self, profile: EaProfile) -> None:
        self.profile = profile
        self.bits = profile.compact_bits
        self.compact: list[tuple[CompactForm[Any, Any], CompactEncoding[Any, Any]]] = [
            (form, found) for form in profile.all_forms if isinstance(form, CompactForm) for found in form.encodings()
        ]
        self.extended = [form for form in profile.all_forms if isinstance(form, ExtendedForm)]

    def match(self, value: int) -> tuple[CompactForm[Any, Any], CompactEncoding[Any, Any]] | None:
        for form, found in self.compact:
            if value & found.pattern.fixed_mask == found.pattern.fixed_value:
                return form, found
        return None

    def escapes(self, length: int) -> list[CompactEncoding[Any, Any]]:
        return [
            found
            for form, found in self.compact
            if isinstance(form, EscapeForm) and found.variant.descriptor_bytes == length
        ]

    def compact_value(self, form: CompactForm[Any, Any], found: CompactEncoding[Any, Any]) -> int:
        return _fill(found.pattern, _registers(form, found.pattern))

    def descriptor(self, form: ExtendedForm, registers: dict[str, int]) -> bytes:
        return _fill(form.encoding, registers).to_bytes(form.descriptor_length(), "big")

    def baseline_descriptor(self, length: int) -> bytes:
        forms = [form for form in self.extended if form.descriptor_length() == length]
        if not forms:
            return bytes(length)
        return self.descriptor(forms[0], _registers(forms[0], forms[0].encoding))

    def choice(self, value: int, payload: int = OTHER, descriptor: bytes | None = None, covers: str = "") -> EaChoice:
        found = self.match(value)
        if found is None:
            return EaChoice(value, covers=covers or f"compact {value:#04x}")
        form, encoding = found
        bits = encoding.payload.bits if encoding.payload is not None else 0
        length = encoding.variant.descriptor_bytes if isinstance(form, EscapeForm) else 0
        chosen = descriptor if descriptor is not None else self.baseline_descriptor(length)
        payload_bytes = _little(payload & ((1 << bits) - 1), bits)
        return EaChoice(value, chosen, payload_bytes, covers or f"{form.identity} compact {value:#04x}")

    def baseline(self, allowed: list[int]) -> EaChoice:
        """The middle compact value that the operand allows among those of a form without a payload or descriptor."""
        plain = []
        for value in allowed:
            found = self.match(value)
            if found is not None and found[1].payload is None and not isinstance(found[0], EscapeForm):
                plain.append(value)
        return self.choice(_middle(plain))

    def cases(self) -> Iterator[EaChoice]:
        for value in range(1 << self.bits):
            yield self.choice(value)
        for form, found in self.compact:
            if found.payload is not None:
                value = self.compact_value(form, found)
                for payload in _boundaries(found.payload.bits):
                    yield self.choice(value, payload, covers=f"{form.identity} payload {payload:#x}")
        for form in self.extended:
            length = form.descriptor_length()
            registers = _registers(form, form.encoding)
            for escape in self.escapes(length):
                value = escape.pattern.fixed_value
                yield self.choice(value, descriptor=self.descriptor(form, registers), covers=f"{form.identity}")
            escape_value = self.escapes(length)[0].pattern.fixed_value
            for letter in registers:
                for register in range(1 << form.encoding.run(letter).width):
                    descriptor = self.descriptor(form, {**registers, letter: register})
                    yield self.choice(
                        escape_value, descriptor=descriptor, covers=f"{form.identity} {letter}={register}"
                    )
        for length in sorted(
            {found.variant.descriptor_bytes for form, found in self.compact if isinstance(form, EscapeForm)}
        ):
            escape_value = self.escapes(length)[0].pattern.fixed_value
            for descriptor in self.descriptor_sample(length):
                yield self.choice(escape_value, descriptor=descriptor, covers=f"descriptor {descriptor.hex()}")

    def descriptor_sample(self, length: int) -> list[bytes]:
        """Every one-byte descriptor; a sample of the longer descriptors that no form matches."""
        bits = 8 * length
        if length == 1:
            return [value.to_bytes(1, "big") for value in range(1 << bits)]
        forms = [form.encoding for form in self.extended if form.descriptor_length() == length]
        free = [
            value
            for value in range(1 << bits)
            if not any(value & pattern.fixed_mask == pattern.fixed_value for pattern in forms)
        ]
        return [free[index * len(free) // SAMPLES].to_bytes(length, "big") for index in range(min(SAMPLES, len(free)))]


def _registers(form: EaForm, pattern: BitPattern) -> dict[str, int]:
    """The middle register of each register field of an EA form's pattern."""
    return {
        letter: _middle(_allowed(field, letter, pattern.run(letter).width, form.path))
        for letter, field in form.register_fields().items()
    }


class Encoder:
    """The bytes of a form variant from its field values, EA choices and payload values."""

    def __init__(self, table: OpcodeSpaceTable) -> None:
        self.table = table

    def encode(
        self,
        form: Form,
        variant: FormVariant,
        fields: dict[str, int],
        eas: dict[str, EaChoice],
        payloads: dict[str, int],
        length: Callable[[int], int] | None = None,
        length_value: int | None = None,
    ) -> bytes | None:
        """length gives the encoded length from the required length, None for a length that the length field cannot
        give; length_value is a length field value instead.
        """
        space = form.opcode_space.get()
        values = {**fields, **{letter: choice.compact for letter, choice in eas.items()}}
        opcode = format(_fill(variant.encoding, values), f"0{variant.encoding.width}b")
        parts = b"".join(choice.descriptor for choice in eas.values())
        parts += b"".join(choice.payload for choice in eas.values())
        parts += b"".join(_little(payloads[operand.name], variant.bits[operand.name]) for operand in form.payload)
        framing = space.framing
        if not self.table.extended(space):
            return _bits(framing.text + opcode) + parts
        required = space.bytes + len(parts)
        encoded = length(required) if length is not None else min(required, self.table.max_length)
        if not self.table.length.base <= encoded <= self.table.max_length:
            return None
        field = self.table.length.field
        value = length_value if length_value is not None else encoded - self.table.length.base
        header = _bits(framing.with_value(field, value).text + opcode)
        return (header + parts)[:encoded].ljust(encoded, bytes([PADDING]))


def _bits(text: str) -> bytes:
    return int(text, 2).to_bytes(len(text) // 8, "big")


class Cases:
    """The encodings of each form of an instruction (see the module docstring for what they cover)."""

    def __init__(self, spec: IsaSpec, table: OpcodeSpaceTable, representatives: list[Instruction]) -> None:
        self.spec = spec
        self.table = table
        self.encoder = Encoder(table)
        self.profiles: dict[str, Profile] = {}
        # One instruction for each way a repeat can take the instruction after it: REP and REPcc, REP only, neither.
        classes: dict[tuple[bool, bool], Instruction] = {}
        for instruction in sorted(representatives, key=lambda found: found.name):
            repeat = instruction.repeat
            key = (repeat is not None and repeat.rep, repeat is not None and repeat.repcc_observes is not None)
            classes.setdefault(key, instruction)
        self.bodies = [
            (instruction.name, self.baseline(instruction, instruction.forms[0], instruction.forms[0].variants[0]))
            for instruction in classes.values()
        ]

    def profile(self, operand: EaOperand) -> Profile:
        found = operand.profile.get()
        return self.profiles.setdefault(found.path, Profile(found))

    def where(self, instruction: Instruction, form: Form) -> str:
        return f"{instruction.path} form {list(instruction.forms).index(form)}"

    def baselines(
        self, instruction: Instruction, form: Form, variant: FormVariant
    ) -> tuple[dict[str, int], dict[str, EaChoice], dict[str, int]]:
        where = self.where(instruction, form)
        fields, eas = {}, {}
        for letter, operand in form.fields.labelled():
            width = variant.encoding.run(letter).width
            allowed = _allowed(operand, letter, width, where)
            if isinstance(operand, EaOperand):
                eas[letter] = self.profile(operand).baseline(allowed)
            else:
                fields[letter] = _middle(allowed)
        payloads = {operand.name: OTHER & ((1 << variant.bits[operand.name]) - 1) for operand in form.payload}
        return fields, eas, payloads

    def baseline(self, instruction: Instruction, form: Form, variant: FormVariant) -> bytes:
        data = self.encoder.encode(form, variant, *self.baselines(instruction, form, variant))
        assert data is not None
        return data

    def of(self, instruction: Instruction) -> Iterator[Case]:
        for number, form in enumerate(instruction.forms):
            for variant_number, variant in enumerate(form.variants):
                for found in self.variant(instruction, number, form, variant_number, variant):
                    if found is not None:
                        yield found

    def variant(
        self, instruction: Instruction, number: int, form: Form, variant_number: int, variant: FormVariant
    ) -> Iterator[Case | None]:
        """The cases of a variant; None for a length that the length field cannot give."""
        name = f"{instruction.name} form {number} variant {variant_number}"
        fields, eas, payloads = self.baselines(instruction, form, variant)
        bodies = self.bodies if any(isinstance(operand, NextInstructionOperand) for operand in form.fixed) else []
        body = bodies[0][1] if bodies else b""
        extended = self.table.extended(form.opcode_space.get())

        def case(
            covers: str,
            fields_: dict[str, int] | None = None,
            eas_: dict[str, EaChoice] | None = None,
            payloads_: dict[str, int] | None = None,
            body_: bytes | None = None,
            **length: Any,
        ) -> Case | None:
            data = self.encoder.encode(
                form, variant, {**fields, **(fields_ or {})}, {**eas, **(eas_ or {})}, payloads_ or payloads, **length
            )
            return None if data is None else Case(f"{name}: {covers}", data, body if body_ is None else body_)

        baseline = case("")
        assert baseline is not None
        yield Case(f"{name}: baseline", baseline.data, body, (instruction.identity, number))
        split = [
            letter for letter, operand in form.fields.labelled() if isinstance(operand, (SizeOperand, TableOperand))
        ]
        domains = [_domain(variant.encoding.run(letter).width) for letter in split]
        for values in itertools.product(*domains, *([bodies] if bodies else [])):
            chosen = dict(zip(split, values, strict=False))
            spelled = ", ".join(f"{letter}={value}" for letter, value in chosen.items())
            if bodies:
                body_name, body_data = values[-1]
                yield case(f"{spelled}, body {body_name}", chosen, body_=body_data)
            else:
                yield case(spelled, chosen)
        for letter, operand in form.fields.labelled():
            if letter in split or isinstance(operand, EaOperand):
                continue
            for value in _domain(variant.encoding.run(letter).width):
                yield case(f"{letter}={value}", {letter: value})
        for letter, operand in form.fields.labelled():
            if not isinstance(operand, EaOperand):
                continue
            for choice in self.profile(operand).cases():
                yield case(f"{letter}: {choice.covers}", eas_={letter: choice})
                if extended and (choice.descriptor or choice.payload):
                    yield case(f"{letter}: {choice.covers}, one byte short", eas_={letter: choice}, length=_short)
        for operand in form.payload:
            for value in _boundaries(variant.bits[operand.name]):
                yield case(f"{operand.name}={value:#x}", payloads_={**payloads, operand.name: value})
        if extended:
            space = form.opcode_space.get()
            yield case("padded", length=lambda required: required + 1)
            yield case("one byte short", length=_short)
            if self.table.length.base < space.bytes:
                yield case("shorter than the opcode space", length=lambda _: self.table.length.base)
            for invalid in self.table.length.invalid:
                yield case(f"length field {invalid}", length_value=invalid)

    def unassigned(self) -> Iterator[Case]:
        """A sample of the values of each opcode space that no form of any instruction matches. A custom space is the
        implementation's; the ISA assigns none of it.
        """
        taken: dict[str, list[BitPattern]] = {}
        for entity in self.spec.registry:
            if isinstance(entity, Instruction):
                for form in entity.forms:
                    taken.setdefault(form.opcode_space.get().name, []).extend(form.bit_patterns())
        generator = random.Random(SEED)
        for space in self.table.spaces:
            if space.custom:
                continue
            patterns = taken.get(space.name, [])
            found: set[int] = set()
            for _ in range(1 << 16):
                if len(found) == SAMPLES:
                    break
                value = generator.getrandbits(space.bits)
                if space.classes:
                    row = generator.choice(space.classes)
                    rest = space.bits - self.table.class_bits
                    value = generator.randint(row.start, row.end) << rest | value & ((1 << rest) - 1)
                if not any(value & pattern.fixed_mask == pattern.fixed_value for pattern in patterns):
                    found.add(value)
            for value in sorted(found):
                framing = space.framing
                if self.table.extended(space):
                    framing = framing.with_value(self.table.length.field, space.bytes - self.table.length.base)
                data = _bits(framing.text + format(value, f"0{space.bits}b"))
                yield Case(f"{space.name} unassigned {value:#x}", data, unassigned=True)


def _short(required: int) -> int:
    return required - 1


# The Sail model.

_SAIL_HELPERS = """
union decode_result = { Decoded : (instruction, int), Rejected : event }

val decode_one : instruction_record -> decode_result
function decode_one(record) =
  try Decoded((decode(record), instruction_length(record[7 .. 0]))) catch { Event(e, _) => Rejected(e) }

// The instruction, the instruction after it, and whether a repeat takes the instruction after it for REP and for a
// REPcc with another condition.
union decode_case = { Alone : decode_result, WithBody : (decode_result, decode_result, bool, bool) }

val with_body : (instruction_record, instruction_record) -> decode_case
function with_body(record, body) = match decode_one(body) {
  Decoded((decoded, bytes)) => {
    let taken : fetched_instruction = struct {decoded = decoded, bytes = bytes};
    WithBody((decode_one(record), Decoded((decoded, bytes)), repeat_allowed(taken, true),
      repeat_allowed(taken, false)))
  },
  Rejected(e) => WithBody((decode_one(record), Rejected(e), false, false)),
}
"""


@dataclass(frozen=True)
class Constructor:
    name: str
    argument: object


@dataclass(frozen=True)
class Reference:
    name: str


_SAIL_TOKEN = re.compile(r"\s*(\[\||\|\]|0x[0-9A-Fa-f]+|0b[01]+|-?\d+|[A-Za-z_][A-Za-z0-9_']*|[(){},=])")


class SailValue:
    """A value as the Sail interpreter prints it: a list, struct, tuple, constructor, reference, number or name."""

    def __init__(self, text: str) -> None:
        self.tokens = _SAIL_TOKEN.findall(text)
        self.at = 0

    def take(self, expected: str | None = None) -> str:
        token = self.tokens[self.at]
        self.at += 1
        if expected is not None and token != expected:
            raise ValueError(f"expected {expected!r}, found {token!r}")
        return token

    def peek(self) -> str:
        return self.tokens[self.at]

    def value(self) -> object:
        token = self.take()
        if token == "[|":
            items: list[object] = []
            if self.peek() == "|]":
                self.take()
                return items
            items.append(self.value())
            while self.take() == ",":
                items.append(self.value())
            return items
        if token == "(":
            return self.parenthesized()
        if token == "struct":
            self.take("{")
            fields: dict[str, object] = {}
            while True:
                name = self.take()
                self.take("=")
                fields[name] = self.value()
                if self.take() == "}":
                    return fields
        if token == "ref":
            return Reference(self.take())
        if token[0].isdigit() or token[0] == "-":
            return int(token, 0)
        if token in ("true", "false"):
            return token == "true"
        if self.at < len(self.tokens) and self.peek() == "(":
            self.take()
            return Constructor(token, self.parenthesized())
        return token

    def parenthesized(self) -> object:
        if self.peek() == ")":
            self.take()
            return ()
        items = [self.value()]
        while self.take() == ",":
            items.append(self.value())
        return tuple(items) if len(items) > 1 else items[0]


_SAIL_UPDATES = {"EA_UPDATE_NONE": "none", "EA_UPDATE_POST_INC": "post_inc", "EA_UPDATE_PRE_DEC": "pre_dec"}
_LLVM_UPDATES = {"EANoUpdate": "none", "EAPostIncrement": "post_inc", "EAPreDecrement": "pre_dec"}


def _ea_form(spec: IsaSpec, profile: str, form: str) -> EaForm:
    (found,) = [
        candidate
        for entity in spec.registry
        if isinstance(entity, EaProfile) and entity.identity == profile
        for candidate in entity.all_forms
        if candidate.identity == form
    ]
    return found


def _segment(spec: IsaSpec, profile: str, form: str, segment: str | None) -> str | None:
    """The segment of an EA operand when its form has a segment field; the default segment is no field's value."""
    address = getattr(_ea_form(spec, profile, form), "address", None)
    return segment if address is not None and address.segment is not None else None


class Normal:
    """The shape that both results take, from the declarations of the representative instructions."""

    def __init__(self, spec: IsaSpec, instructions: list[Instruction]) -> None:
        self.spec = spec
        self.instructions = {instruction.identity: instruction for instruction in instructions}

    def instruction(self, identity: str) -> Instruction:
        if identity not in self.instructions:
            raise ValueError(f"{identity} is not a representative instruction")
        return self.instructions[identity]

    # Sail.

    def sail(self, value: object) -> Result:
        try:
            return self._sail(value)
        except (ValueError, KeyError, TypeError) as error:
            return f"unreadable Sail result {value!r}: {error}"

    def _sail(self, value: object) -> Result:
        assert isinstance(value, Constructor)
        if value.name == "Alone":
            return self._sail_decoded(value.argument)
        header, body, rep, repcc = value.argument
        found = self._sail_decoded(header)
        inner = self._sail_decoded(body)
        if found is None or inner is None:
            return None
        assert isinstance(found, Read) and isinstance(inner, Read)
        instruction = self.instruction(found.instruction)
        operands = dict(found.operands)
        mnemonic = instruction.forms[found.form].mnemonic_operand(instruction.path)
        is_rep = mnemonic is not None and any(alias.value == operands[mnemonic.name] for alias in instruction.aliases)
        if not (rep if is_rep else repcc):
            return None
        (name,) = [
            operand.name
            for operand in instruction.forms[found.form].fixed
            if isinstance(operand, NextInstructionOperand)
        ]
        operands[name] = Read(inner.instruction, inner.form, inner.operands, 0)
        return Read(found.instruction, found.form, tuple(sorted(operands.items())), found.length + inner.length)

    def _sail_decoded(self, value: object) -> Result:
        assert isinstance(value, Constructor)
        if value.name == "Rejected":
            return None
        decoded, length = value.argument
        assert isinstance(decoded, Constructor)
        found = re.fullmatch(r"(\w+)_FORM(\d+)", decoded.name)
        if found is None:
            raise ValueError(f"no form in {decoded.name}")
        instruction = self.instruction(found.group(1))
        number = int(found.group(2))
        form = instruction.forms[number]
        fields = decoded.argument if isinstance(decoded.argument, dict) else {}
        operands = {operand.name: self._sail_operand(operand, fields[operand.name]) for operand in form.operands()}
        return Read(instruction.identity, number, tuple(sorted(operands.items())), length)

    def _sail_operand(self, operand: Operand, value: object) -> object:
        if isinstance(operand, NextInstructionOperand):
            return None
        if isinstance(operand, TableOperand):
            assert isinstance(value, str)
            names = [row.names()[0] for row in operand.table.get().rows]
            return max((name for name in names if value.endswith("_" + name)), key=len)
        if isinstance(operand, EaOperand):
            assert isinstance(value, dict)
            profile = str(value["profile"]).removeprefix("EA_PROFILE_")
            form = str(value["form"]).split("_", 1)[1]
            segment = value["segment"]
            assert isinstance(segment, Reference)
            return EaRead(
                profile,
                form,
                _segment(self.spec, profile, form, segment.name),
                _sail_option(value["base"]),
                _SAIL_UPDATES[str(value["base_update"])],
                _sail_option(value["index"]),
                _SAIL_UPDATES[str(value["index_update"])],
                int(value["payload"]) & MASK,
                int(value["payload_bits"]),
            )
        if isinstance(value, Reference):
            return value.name
        if isinstance(value, tuple):
            return tuple(item.name for item in value if isinstance(item, Reference))
        if isinstance(value, int) and not isinstance(operand, (SizeOperand, FixedSizeOperand)):
            return value & MASK
        return value

    # LLVM.

    def llvm(self, instruction: Any, length: int, names: dict[int, str], rows: list[EaRow]) -> Result:
        try:
            return self._llvm(instruction, length, names, rows)
        except (ValueError, KeyError, IndexError, TypeError) as error:
            return f"unreadable LLVM result {instruction!r}: {error}"

    def _llvm(self, instruction: Any, length: int, names: dict[int, str], rows: list[EaRow]) -> Read:
        number, name, given = instruction
        record = name or names[number]
        identity = max((found for found in self.instructions if record.startswith(found + "_")), key=len)
        form_number, _, *values = record[len(identity) + 1 :].split("_")
        declared = self.instructions[identity]
        form = declared.forms[int(form_number)]
        split = [
            operand for operand in form.operands() if isinstance(operand, (SizeOperand, FixedSizeOperand, TableOperand))
        ]
        operands: dict[str, object] = {}
        for operand, value in zip(split, values, strict=True):
            operands[operand.name] = _split_value(operand, value)
        queue = list(given)
        for listed in form.syntax_order:
            operand = listed.get()
            if operand.name in operands:
                continue
            if isinstance(operand, EaOperand):
                taken, queue = queue[:EA_SUB_OPERANDS], queue[EA_SUB_OPERANDS:]
                operands[operand.name] = self._llvm_ea(taken, rows)
                continue
            kind, value = queue.pop(0)
            if isinstance(operand, NextInstructionOperand):
                inner = self._llvm(value, 0, names, rows)
                operands[operand.name] = inner
            elif isinstance(operand, RegisterPairOperand):
                operands[operand.name] = _pair(operand, value)
            elif kind == "imm":
                operands[operand.name] = value & MASK
            else:
                operands[operand.name] = value
        if queue:
            raise ValueError(f"operands {queue} are left over")
        return Read(identity, int(form_number), tuple(sorted(operands.items())), length)

    def _llvm_ea(self, taken: list[tuple[str, Any]], rows: list[EaRow]) -> EaRead:
        (_, selector), (_, descriptor), (_, segment), (_, base), (_, index), (_, value) = taken
        compact = rows[selector]
        chosen = rows[descriptor] if descriptor >= 0 else compact
        return EaRead(
            compact.profile,
            chosen.form,
            _segment(self.spec, compact.profile, chosen.form, segment or None),
            base or None,
            chosen.base_update,
            index or None,
            chosen.index_update,
            value & MASK,
            compact.payload_bits,
        )


def _sail_option(value: object) -> str | None:
    assert isinstance(value, Constructor)
    if value.name == "None":
        return None
    assert isinstance(value.argument, Reference)
    return value.argument.name


def _split_value(operand: Operand, name: str) -> object:
    if isinstance(operand, FixedSizeOperand):
        size = operand.size.get()
        if size.name != name:
            raise ValueError(f"{operand.name} is {size.name}, not {name}")
        return size.bytes * 8
    (row,) = [row for row in operand.table.get().rows if row.names()[0] == name]
    if isinstance(operand, SizeOperand):
        return row.target.bytes * 8
    return name


def _pair(operand: RegisterPairOperand, name: str) -> tuple[str, ...]:
    group = operand.group.get()
    notation = group.pair_notation or ""
    found = re.fullmatch(re.escape(notation.removesuffix("n")) + r"(\d+)", name)
    if found is None:
        raise ValueError(f"{name} is not a pair of {group.path}")
    number = int(found.group(1))
    members = {register.encoding: register.name for register in group.members}
    return (members[2 * number], members[2 * number + 1])


# The LLVM build.


@dataclass(frozen=True)
class EaRow:
    """A row of the target's EA encoding array, as TableGen sorted it."""

    profile: str
    form: str
    payload_bits: int
    base_update: str
    index_update: str


_ROW = re.compile(r'\{ \d+ /\* "(\w+)" \*/, \d+ /\* "(\w+)" \*/, (.*?) \}, // (\d+)')
_MC_TOKEN = re.compile(
    r"<MCInst #?(\d+)(?: (\w+))?|<MCOperand Reg:(\w*)>|<MCOperand Imm:(-?\d+)>|(<MCOperand Inst:\()|(\)>)|(>)"
)


class Llvm:
    def __init__(self, build: Path, features: list[str]) -> None:
        self.mc = build / "bin/llvm-mc"
        generated = build / "lib/Target/Bedrock"
        self.attributes = ",".join(f"+{feature}" for feature in features)
        self.rows = self._rows(generated / "BedrockGenSearchableTables.inc")
        self.names = self._names(generated / "BedrockGenInstrInfo.inc")

    @staticmethod
    def _rows(path: Path) -> list[EaRow]:
        text = path.read_text()
        start = text.index("BedrockEAEncodings[] = {")
        rows: list[EaRow] = []
        for found in _ROW.finditer(text[start : text.index("};", start)]):
            columns = [column.strip() for column in found.group(3).split(",")]
            assert int(found.group(4)) == len(rows)
            rows.append(
                EaRow(
                    found.group(1),
                    found.group(2),
                    int(columns[6], 0),
                    _LLVM_UPDATES[columns[15]],
                    _LLVM_UPDATES[columns[19]],
                )
            )
        return rows

    @staticmethod
    def _names(path: Path) -> dict[int, str]:
        return {int(number): name for name, number in re.findall(r"^\s+(\w+)\s+= (\d+),", path.read_text(), re.M)}

    def disassemble(self, data: bytes) -> tuple[Any, int] | None:
        """The first instruction that llvm-mc reads from data and its length, or None when it rejects byte 0."""
        line = " ".join(f"0x{byte:02x}" for byte in data) + "\n"
        result = subprocess.run(
            [
                str(self.mc),
                "--triple=bedrock",
                f"-mattr={self.attributes}",
                "--disassemble",
                "-show-inst",
                "-show-encoding",
            ],
            input=line,
            capture_output=True,
            text=True,
            check=False,
        )
        if result.returncode != 0 and "invalid instruction encoding" not in result.stderr:
            raise AssertionError(result.stderr)
        if "<stdin>:1:1: warning: invalid instruction encoding" in result.stderr:
            return None
        blocks = re.split(r"\n(?=\t)", "\n" + result.stdout)
        first = next(block for block in blocks if block.startswith("\t"))
        encoding = re.search(r"encoding: \[([^\]]*)\]", first)
        assert encoding is not None, first
        tokens = _MC_TOKEN.findall(first[first.index("<MCInst") :])
        instruction, rest = _mc_instruction(tokens)
        assert not rest, rest
        return instruction, len(encoding.group(1).split(","))


def _mc_instruction(tokens: list[tuple[str, ...]]) -> tuple[Any, list[tuple[str, ...]]]:
    """(number, record name or None, [(kind, value)]) of the MCInst at the start of tokens, and the tokens after it."""
    number, name = tokens[0][0], tokens[0][1]
    operands: list[tuple[str, Any]] = []
    rest = tokens[1:]
    while True:
        _, _, register, immediate, inst, close, end = rest[0]
        rest = rest[1:]
        if end:
            return (int(number), name or None, operands), rest
        if inst:
            inner, rest = _mc_instruction(rest)
            assert rest[0][5], rest[0]
            rest = rest[1:]
            operands.append(("inst", inner))
        elif immediate:
            operands.append(("imm", int(immediate)))
        else:
            operands.append(("reg", register))


# The tests.


@pytest.fixture(scope="module")
def llvm_build() -> Path:
    value = os.environ.get(LLVM_BUILD)
    if not value:
        pytest.fail(f"{LLVM_BUILD} names no llvm-project build directory")
    build = Path(value)
    if not (build / "bin/llvm-mc").is_file():
        pytest.fail(f"{build} has no bin/llvm-mc")
    return build


@pytest.fixture(scope="module")
def representatives(spec: IsaSpec) -> list[Instruction]:
    return [entity for entity in spec.registry if isinstance(entity, Instruction) and entity.name in LISTED]


@pytest.fixture(scope="module")
def members(spec_root: Path) -> list[str]:
    yaml = YAML(typ="safe")
    return [
        member.name
        for _, member in instruction_directories(spec_root / "isa")
        if yaml.load(member / DECLARATION)["name"] in LISTED
    ]


@pytest.fixture(scope="module")
def cases(spec: IsaSpec, representatives: list[Instruction]) -> Cases:
    (table,) = [entity for entity in spec.registry if isinstance(entity, OpcodeSpaceTable)]
    return Cases(spec, table, representatives)


def _requirements(representatives: list[Instruction]) -> list[Any]:
    found = {
        field.path: field
        for instruction in representatives
        for form in instruction.forms
        for field in form.requirements
    }
    return [found[path] for path in sorted(found)]


def _compare(
    spec: IsaSpec,
    representatives: list[Instruction],
    tree: Any,
    build: Path,
    chosen: list[Case],
) -> list[str]:
    """One line for each case that the two decoders read differently, that both read as another form than the one it
    came from, or that both read although no form matches it.
    """
    (table,) = [entity for entity in spec.registry if isinstance(entity, OpcodeSpaceTable)]
    requirements = _requirements(representatives)
    # The LLVM feature of a required CPUID field is the field's identity (BedrockGenFeatures.td).
    llvm = Llvm(build, [field.identity.lower().replace("_", "-") for field in requirements])
    setup = "".join(f"  {cpuid.predicate(spec, field).replace(' == ', ' = ')};\n" for field in requirements)
    entries = ",\n    ".join(
        f"with_body({_record(case.data, table)}, {_record(case.body, table)})"
        if case.body
        else f"Alone(decode_one({_record(case.data, table)}))"
        for case in chosen
    )
    scenario = (
        _SAIL_HELPERS
        + f"""
val scenario : unit -> list(decode_case)
function scenario() = {{
{setup}  [| {entries} |]
}}
"""
    )
    sail_values = SailValue(tree.evaluate(scenario, "scenario()")).value()
    assert isinstance(sail_values, list) and len(sail_values) == len(chosen)
    normal = Normal(spec, representatives)
    with ThreadPoolExecutor(max_workers=8) as pool:
        disassembled = list(pool.map(llvm.disassemble, (case.stream for case in chosen)))
    lines = []
    for case, sail_value, found in zip(chosen, sail_values, disassembled, strict=True):
        sail = normal.sail(sail_value)
        read = None if found is None else normal.llvm(found[0], found[1], llvm.names, llvm.rows)
        shown = case.stream.hex(" ")
        if sail != read:
            lines.append(f"{case.covers} [{shown}]: Sail {sail}, LLVM {read}")
        elif case.form is not None and not (isinstance(sail, Read) and (sail.instruction, sail.form) == case.form):
            lines.append(f"{case.covers} [{shown}]: both read {sail}, not {case.form}")
        elif case.unassigned and sail is not None:
            lines.append(f"{case.covers} [{shown}]: both read {sail}")
    return lines


def _record(data: bytes, table: OpcodeSpaceTable) -> str:
    """The Sail instruction record of data: byte i in bits 8i + 7 .. 8i, as long as the longest encoded length."""
    length = table.max_length
    return f"0x{int.from_bytes(data[:length], 'little'):0{2 * length}X}"


def _report(lines: list[str], count: int) -> str:
    shown = "\n".join(lines[:40])
    return f"{len(lines)} of {count} encodings disagree:\n{shown}"


@pytest.mark.parametrize("name", LISTED)
def test_both_decoders_read_each_encoding_of_the_instruction_alike(
    spec: IsaSpec,
    representatives: list[Instruction],
    members: list[str],
    cases: Cases,
    shared_tree: Any,
    llvm_build: Path,
    name: str,
) -> None:
    (instruction,) = [found for found in representatives if found.name == name]
    chosen = list(cases.of(instruction))
    lines = _compare(spec, representatives, shared_tree(members), llvm_build, chosen)
    assert not lines, _report(lines, len(chosen))


def test_both_decoders_reject_unassigned_opcode_values(
    spec: IsaSpec,
    representatives: list[Instruction],
    members: list[str],
    cases: Cases,
    shared_tree: Any,
    llvm_build: Path,
) -> None:
    chosen = list(cases.unassigned())
    assert chosen
    lines = _compare(spec, representatives, shared_tree(members), llvm_build, chosen)
    assert not lines, _report(lines, len(chosen))
