"""The two decoders made from the same declarations read each encoding alike (U-172, design D7), and the line that the
disassembler writes assembles back.

The encodings come from the declarations: the bit pattern of each form variant with its fields filled in, the forms of
the profile of each EA operand, and payloads of each declared width, laid out as the Encoding chapter gives (Instruction
Record, Payload Order, Bit and Byte Order). The decode of the Sail model and the disassembler of the LLVM build that
BEDROCK_LLVM_BUILD names (llvm-mc --disassemble -show-inst) read the same bytes. Each result becomes one shape, the
instruction, the form, the value of each operand and the encoded length, or a rejection, and the two must be equal.
Neither decoder gives an expected value; the declarations give the encodings, and the decoders are compared with each
other. The comparison covers every instruction that the list files name (spec toolchain/decode-agreement).

Coverage. Each decoder reads a field from its own run of header bits (Bit and Byte Order section), and only the EA
field selects what follows the header, so the value of one field does not change how another field is read. Each field
therefore goes through its values while the other fields hold a baseline value that the declaration allows, one field
at a time. The product of every field's values (ADD <ea>, Rn has 4 * 16 * 128 combinations before its payloads) would
multiply the cases without reading any field another way. The baseline gives the operands of an overlap (Restrictions,
Operand overlap) different registers, and the operands of a sum (Restrictions, Operand sum) values whose sum is less
than the limit. The fields that LLVM splits into records, the size field and a table field in the mnemonic or in a
/name suffix (design D3), and the instruction after the instruction, which decides whether the repeat takes it, go
through their combinations, since each combination is a record of its own. A field of at most 8 bits takes every value,
the values that the declaration does not allow included; a wider field and a payload take 0, both ends of the signed
and the unsigned range and one value between. A payload whose operand allows only some values (a table's rows) takes,
besides, every value when it is at most 8 bits wide, and otherwise both ends of each run of allowed values and the
value just outside each end.

A register field, of the instruction or of an EA form, takes both ends and the middle of the values that select a
register of its group, both ends and the middle of the values that select none, and the value of each field that an
overlap pairs it with. Each decoder reads a register field as an index into the group's registers, so the values
between the ends read the same way; every value of every register field would make three quarters of the cases
(design Risks) and keep the comparison from finishing in the time of a CI job.

An EA field takes every compact value, every extended form after every escape of its descriptor length, the register
field values above for each register field of an extended form, a sample of the descriptors that no form matches, and
every payload value of every compact encoding with a payload. The value of an immediate payload is its value at the
width of the operand (U-280), so the payload values of an immediate form also go with each value of the size field. A
descriptor that a form matches is read through that form, and the descriptors that no form matches take one rejection,
so a sample covers them at every descriptor length. An extended framing also takes a padded length, a length one byte
short of the required length, a length shorter than the opcode space and each invalid value of the length field. The
required length of an EA choice depends on its form and its payload width, not on its register values, so one byte
short is taken once for each extended EA form and each compact encoding with a payload.

Assembling back (spec toolchain/decode-agreement, Assembling back). The line that the disassembler writes for each
encoding that both decoders read alike goes back to the assembler. Disassembling the bytes that the assembler writes
must give the same line, the same instruction with the same operand values. Two lines write the same values when they
differ only in a displacement of 0, which a line can leave out (Instruction Statements section; the assembler may
encode [R1 + 0] with a form without a displacement, which the disassembler writes [R1]), or in the literal of an
integer, when both literals give the same value at 64 bits (0x0 and 0, -1 and 0xffffffffffffffff). The Assembly Length
section of the Encoding chapter decides the length. A line with LEN n gives n bytes. A line without it gives the
encoding with the shortest required length (U-279), so the length is at most the length that the line was read from; it
is shorter when another form encodes the line in fewer bytes. A payload that a fixup fills has no bytes until an object
file is written, which the target does not write yet, so for such a line the assembler's own line and length stand for
the bytes.

Each decoder reads many encodings at a time: the Sail interpreter of the model stays open and evaluates the cases of an
instruction as one list, and llvm-mc reads one input with one encoding to a line, each line an atomic block so that a
rejection ends the line.
"""

from __future__ import annotations

import itertools
import os
import pickle
import random
import re
import select
import subprocess
import threading
from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass, replace
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

import pytest
from conftest import once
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
from bedrock.instruction.operand.group import GroupOperand
from bedrock.instruction.operand.group.register_pair import RegisterPairOperand
from bedrock.instruction.operand.next_instruction import NextInstructionOperand
from bedrock.instruction.operand.size import SizeOperand
from bedrock.instruction.operand.table import TableOperand
from bedrock.instruction.syntax import SyntaxPlace
from bedrock.isa import IsaSpec
from bedrock.opcode_space.table import OpcodeSpaceTable
from bedrock.register.group_selector import GroupSelectorMixin
from bedrock.sail import cpuid
from bedrock.tablegen.operand.ea import IMMEDIATE_KINDS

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
# The unassigned opcode values of each opcode space, and the descriptors that no form matches, in the sample.
SAMPLES = 16
SEED = 172
MASK = (1 << 64) - 1
# A field this wide or narrower takes every value.
WHOLE_FIELD_BITS = 8
# The MCInst operands of an EA operand: the EA encoding row, the descriptor row or -1, segment, base, index, value.
EA_SUB_OPERANDS = 6
# The table fields that LLVM splits into records: in the mnemonic (JNE) and in a /name suffix (CMPXCHG.Q/ACQUIRE).
SPLIT_PLACES = (SyntaxPlace.MNEMONIC, SyntaxPlace.ORDER)
# The longest wait, in seconds, for the Sail interpreter to read the cases of one instruction.
SAIL_TIMEOUT = 3600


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


def _ends(values: list[int]) -> set[int]:
    """Both ends and the middle of values."""
    return {values[0], _middle(values), values[-1]} if values else set()


def _register_domain(allowed: list[int], bits: int, partners: Iterable[int] = ()) -> list[int]:
    """The values that a register field takes (see the module docstring)."""
    taken = set(allowed)
    return sorted(_ends(allowed) | _ends([value for value in range(1 << bits) if value not in taken]) | set(partners))


def _payload_domain(operand: Operand, bits: int, where: str) -> list[int]:
    """The values that a payload takes (see the module docstring)."""
    found = operand.payload_values(bits, where)
    if found is None:
        return _boundaries(bits)
    if bits <= WHOLE_FIELD_BITS:
        return list(range(1 << bits))
    values = set(_boundaries(bits))
    for start, end in _runs(sorted(found)):
        values |= {start, end, start - 1, end + 1}
    return sorted(value for value in values if 0 <= value < 1 << bits)


def _runs(values: list[int]) -> Iterator[tuple[int, int]]:
    """The first and the last value of each run of consecutive values."""
    start = previous = values[0]
    for value in values[1:]:
        if value != previous + 1:
            yield start, previous
            start = value
        previous = value
    yield start, previous


def _payload_baseline(operand: Operand, bits: int, where: str) -> int:
    found = operand.payload_values(bits, where)
    return OTHER & ((1 << bits) - 1) if found is None else _middle(sorted(found))


@dataclass(frozen=True)
class EaChoice:
    compact: int
    descriptor: bytes = b""
    payload: bytes = b""
    covers: str = ""
    # The choice also goes with a length one byte short of its required length.
    short: bool = False
    # The choice is an immediate payload, whose value is the value at the width of the operand, so it also goes with
    # each operation size.
    immediate: bool = False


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

    def choice(
        self, value: int, payload: int = OTHER, descriptor: bytes | None = None, covers: str = "", short: bool = False
    ) -> EaChoice:
        found = self.match(value)
        if found is None:
            return EaChoice(value, covers=covers or f"compact {value:#04x}")
        form, encoding = found
        bits = encoding.payload.bits if encoding.payload is not None else 0
        length = encoding.variant.descriptor_bytes if isinstance(form, EscapeForm) else 0
        chosen = descriptor if descriptor is not None else self.baseline_descriptor(length)
        payload_bytes = _little(payload & ((1 << bits) - 1), bits)
        return EaChoice(value, chosen, payload_bytes, covers or f"{form.identity} compact {value:#04x}", short)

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
                for number, payload in enumerate(_boundaries(found.payload.bits)):
                    covers = f"{form.identity} payload {payload:#x}"
                    choice = self.choice(value, payload, covers=covers, short=number == 0)
                    yield replace(choice, immediate=form.kind in IMMEDIATE_KINDS)
        for form in self.extended:
            length = form.descriptor_length()
            registers = _registers(form, form.encoding)
            for number, escape in enumerate(self.escapes(length)):
                value = escape.pattern.fixed_value
                descriptor = self.descriptor(form, registers)
                yield self.choice(value, descriptor=descriptor, covers=f"{form.identity}", short=number == 0)
            escape_value = self.escapes(length)[0].pattern.fixed_value
            for letter, field in form.register_fields().items():
                width = form.encoding.run(letter).width
                for register in _register_domain(_allowed(field, letter, width, form.path), width):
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
        """A sample of the descriptors of length bytes that no form matches."""
        forms = [form.encoding for form in self.extended if form.descriptor_length() == length]
        free = [
            value
            for value in range(1 << (8 * length))
            if not any(value & pattern.fixed_mask == pattern.fixed_value for pattern in forms)
        ]
        return [free[index * len(free) // SAMPLES].to_bytes(length, "big") for index in range(min(SAMPLES, len(free)))]


def _registers(form: EaForm, pattern: BitPattern) -> dict[str, int]:
    """The middle register of each register field of an EA form's pattern."""
    return {
        letter: _middle(_allowed(field, letter, pattern.run(letter).width, form.path))
        for letter, field in form.register_fields().items()
    }


def _splits(operand: Operand) -> bool:
    """LLVM writes the value of the operand into the record's mnemonic and so makes a record for each value."""
    return isinstance(operand, SizeOperand) or (
        isinstance(operand, TableOperand) and operand.syntax_place in SPLIT_PLACES
    )


# Operand overlaps (Restrictions, Operand overlap): two operands whose register fields select the same register.


def _overlap_fields(form: Form, operand: Operand) -> list[tuple[str, str, int]]:
    """(group, letter, registers per field value) of each register field that the operand names; an operand made of
    other operands names the register fields of its parts.
    """
    if operand.parts:
        return [found for part in operand.parts for found in _overlap_fields(form, part.get())]
    letters = {found.name: letter for letter, found in form.fields.labelled()}
    if isinstance(operand, GroupOperand) and operand.name in letters:
        return [(operand.group.get().path, letters[operand.name], operand.per_value)]
    return []


def _same_register(first: int, first_per: int, second: int, second_per: int) -> bool:
    """Two field values select a register in common."""
    return first * first_per <= second * second_per + second_per - 1 and (
        second * second_per <= first * first_per + first_per - 1
    )


def _overlapping(form: Form) -> Iterator[tuple[str, int, str, int]]:
    """(letter, per value, letter, per value) of each pair of register fields of one group that an overlap pairs."""
    for overlap in form.overlaps:
        first, second = (part.get() for part in overlap.operands)
        for a_group, a, a_per in _overlap_fields(form, first):
            for b_group, b, b_per in _overlap_fields(form, second):
                if a_group == b_group:
                    yield a, a_per, b, b_per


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

    def __init__(self, spec: IsaSpec, table: OpcodeSpaceTable, instructions: list[Instruction]) -> None:
        self.spec = spec
        self.table = table
        self.encoder = Encoder(table)
        self.profiles: dict[str, Profile] = {}
        # One instruction for each way a repeat can take the instruction after it: REP and REPcc, REP only, neither.
        classes: dict[tuple[bool, bool], Instruction] = {}
        for instruction in sorted(instructions, key=lambda found: found.name):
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

    def allowed(self, instruction: Instruction, form: Form, variant: FormVariant) -> dict[str, list[int]]:
        where = self.where(instruction, form)
        return {
            letter: _allowed(operand, letter, variant.encoding.run(letter).width, where)
            for letter, operand in form.fields.labelled()
        }

    def baselines(
        self, instruction: Instruction, form: Form, variant: FormVariant
    ) -> tuple[dict[str, int], dict[str, EaChoice], dict[str, int]]:
        where = self.where(instruction, form)
        allowed = self.allowed(instruction, form, variant)
        fields, eas = {}, {}
        for letter, operand in form.fields.labelled():
            if isinstance(operand, EaOperand):
                eas[letter] = self.profile(operand).baseline(allowed[letter])
            else:
                fields[letter] = _middle(allowed[letter])
        for a, a_per, b, b_per in _overlapping(form):
            if _same_register(fields[a], a_per, fields[b], b_per):
                ordered = sorted(allowed[b], key=lambda value: abs(value - fields[b]))
                fields[b] = next(value for value in ordered if not _same_register(fields[a], a_per, value, b_per))
        letters = {operand.name: letter for letter, operand in form.fields.labelled()}
        for limit in form.sums:
            a, b = (letters[part.get().name] for part in limit.operands)
            size = limit.below.get()
            assert isinstance(size, SizeOperand)
            (row,) = [row for row in size.table.get().rows if row.value == fields[letters[size.name]]]
            bits = row.target.bytes * 8
            if fields[a] + fields[b] >= bits:
                fields[a] = (bits - 1) // 2
                fields[b] = bits - 1 - fields[a]
        payloads = {
            operand.name: _payload_baseline(operand, variant.bits[operand.name], where) for operand in form.payload
        }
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

    def domain(
        self, form: Form, variant: FormVariant, letter: str, allowed: list[int], fields: dict[str, int]
    ) -> list[int]:
        """The values that a field other than an EA field or a split field takes."""
        width = variant.encoding.run(letter).width
        if not isinstance(form.fields.label(letter), GroupSelectorMixin):
            return _domain(width)
        partners = set()
        for a, a_per, b, b_per in _overlapping(form):
            if letter == b:
                partners.add(fields[a] * a_per // b_per)
            if letter == a:
                partners.add(fields[b] * b_per // a_per)
        return _register_domain(allowed, width, partners)

    def variant(
        self, instruction: Instruction, number: int, form: Form, variant_number: int, variant: FormVariant
    ) -> Iterator[Case | None]:
        """The cases of a variant; None for a length that the length field cannot give."""
        name = f"{instruction.name} form {number} variant {variant_number}"
        where = self.where(instruction, form)
        fields, eas, payloads = self.baselines(instruction, form, variant)
        allowed = self.allowed(instruction, form, variant)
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
        split = [letter for letter, operand in form.fields.labelled() if _splits(operand)]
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
            for value in self.domain(form, variant, letter, allowed[letter], fields):
                yield case(f"{letter}={value}", {letter: value})
        for letter, operand in form.fields.labelled():
            if not isinstance(operand, EaOperand):
                continue
            for choice in self.profile(operand).cases():
                yield case(f"{letter}: {choice.covers}", eas_={letter: choice})
                if extended and choice.short:
                    yield case(f"{letter}: {choice.covers}, one byte short", eas_={letter: choice}, length=_short)
            sizes = [found for found in split if isinstance(form.fields.label(found), SizeOperand)]
            for choice in self.profile(operand).cases():
                if not choice.immediate:
                    continue
                for size in sizes:
                    for value in _domain(variant.encoding.run(size).width):
                        if value != fields[size]:
                            yield case(f"{size}={value}, {letter}: {choice.covers}", {size: value}, {letter: choice})
        for operand in form.payload:
            for value in _payload_domain(operand, variant.bits[operand.name], where):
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

// An encoding, and the instruction after it when it is a repeat.
union decode_input = { Single : instruction_record, Pair : (instruction_record, instruction_record) }

val decode_inputs : list(decode_input) -> list(decode_case)
function decode_inputs(inputs) = match inputs {
  [||] => [||],
  Single(record) :: rest => Alone(decode_one(record)) :: decode_inputs(rest),
  Pair((record, body)) :: rest => with_body(record, body) :: decode_inputs(rest),
}
"""


def _record(data: bytes, table: OpcodeSpaceTable) -> str:
    """The Sail instruction record of data: byte i in bits 8i + 7 .. 8i, as long as the longest encoded length."""
    length = table.max_length
    return f"0x{int.from_bytes(data[:length], 'little'):0{2 * length}X}"


class SailDecoder:
    """The Sail interpreter of a model, open for the decoding of many lists of cases. decode_cases sets each CPUID
    field that a form requires and decodes each case.
    """

    def __init__(self, files: list[Path], z3_memo: Path, setup: str, table: OpcodeSpaceTable) -> None:
        self.table = table
        self.directory = TemporaryDirectory()
        helpers = Path(self.directory.name) / "decode_cases.sail"
        helpers.write_text(
            _SAIL_HELPERS
            + "\nval decode_cases : list(decode_input) -> list(decode_case)\n"
            + f"function decode_cases(inputs) = {{\n{setup}  decode_inputs(inputs)\n}}\n"
        )
        self.process = subprocess.Popen(
            ["sail", "-i", "--memo-z3-path", str(z3_memo), *map(str, files), str(helpers)],
            cwd=self.directory.name,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
        )

    def decode(self, cases: list[Case]) -> list[object]:
        """The decode_case of each case, as SailValue reads it."""
        entries = ", ".join(
            f"Pair(({_record(case.data, self.table)}, {_record(case.body, self.table)}))"
            if case.body
            else f"Single({_record(case.data, self.table)})"
            for case in cases
        )
        values = SailValue(self.evaluate(f"decode_cases([| {entries} |])")).value()
        assert isinstance(values, list) and len(values) == len(cases)
        return values

    def evaluate(self, expression: str) -> str:
        """The value of expression, as the interpreter prints it. A string expression after it marks the end of the
        output, which an expression that fails its type check leaves without a result.
        """
        end = '"end of the scenario"'
        assert self.process.stdin is not None and self.process.stdout is not None
        stdin, stdout = self.process.stdin, self.process.stdout

        def write() -> None:
            stdin.write(f"{expression}\n:run\n{end}\n:run\n".encode())
            stdin.flush()

        writer = threading.Thread(target=write)
        writer.start()
        output = bytearray()
        marker = f"Result = {end}".encode()
        while marker not in output:
            ready, _, _ = select.select([stdout], [], [], SAIL_TIMEOUT)
            chunk = os.read(stdout.fileno(), 1 << 20) if ready else b""
            if not chunk:
                writer.join()
                raise AssertionError(f"the Sail interpreter stopped or took too long:\n{output.decode()[-4000:]}")
            output += chunk
        writer.join()
        text = re.sub(r"\x1b\[[0-9;]*[A-Za-z]", "", output.decode())
        found = re.findall(r"Result = (.*)", text)
        assert len(found) == 2, text[-4000:]
        return found[0].strip()

    def close(self) -> None:
        assert self.process.stdin is not None
        self.process.stdin.close()
        self.process.wait()
        self.directory.cleanup()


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
    """The shape that both results take, from the declarations of the instructions that the list files name."""

    def __init__(self, spec: IsaSpec, instructions: list[Instruction]) -> None:
        self.spec = spec
        self.instructions = {instruction.identity: instruction for instruction in instructions}
        self.records: dict[str, tuple[str, list[str]]] = {}

    def instruction(self, identity: str) -> Instruction:
        if identity not in self.instructions:
            raise ValueError(f"{identity} is not an instruction that the list files name")
        return self.instructions[identity]

    def record(self, name: str) -> tuple[str, list[str]]:
        """The instruction of an LLVM record and the parts of the name after it: form, variant and split values."""
        if name not in self.records:
            identity = max((found for found in self.instructions if name.startswith(found + "_")), key=len)
            self.records[name] = (identity, name[len(identity) + 1 :].split("_"))
        return self.records[name]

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
        identity, (form_number, _, *values) = self.record(name or names[number])
        declared = self.instructions[identity]
        form = declared.forms[int(form_number)]
        split = [operand for operand in form.operands() if _splits(operand) or isinstance(operand, FixedSizeOperand)]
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
            if operand.parts:
                # An address is written as its parts, each an operand of the record (VGATHER).
                for part in operand.parts:
                    kind, value = queue.pop(0)
                    operands[part.get().name] = value & MASK if kind == "imm" else value
                operands[operand.name] = ()
                continue
            kind, value = queue.pop(0)
            if isinstance(operand, NextInstructionOperand):
                inner = self._llvm(value, 0, names, rows)
                operands[operand.name] = inner
            elif isinstance(operand, RegisterPairOperand):
                operands[operand.name] = _pair(operand, value)
            elif isinstance(operand, TableOperand):
                operands[operand.name] = _row_name(operand, value)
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


def _row_name(operand: TableOperand, value: int) -> str:
    """The name of the table row whose value an operand of the record holds (FMOVCR's constant ID)."""
    (row,) = [row for row in operand.table.get().rows if row.value == value]
    return str(row.names()[0])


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


@dataclass(frozen=True)
class Written:
    """An instruction that llvm-mc wrote: its line, its MCInst, its encoded length and its bytes. A payload that a
    fixup fills leaves the bytes unknown (None).
    """

    line: str
    instruction: Any
    length: int
    data: bytes | None


_ROW = re.compile(r'\{ \d+ /\* "(\w+)" \*/, \d+ /\* "(\w+)" \*/, (.*?) \}, // (\d+)')
_MC_TOKEN = re.compile(
    r"<MCInst #?(\d+)(?: (\w+))?|<MCOperand Reg:(\w*)>|<MCOperand Imm:(-?\d+)>|(<MCOperand Inst:\()|(\)>)|(>)"
)
_WARNING = re.compile(r"^<stdin>:(\d+):(\d+): warning: (.*)$", re.M)
_ERROR = re.compile(r"^<stdin>:(\d+):(\d+): error: (.*)$", re.M)
# A rejection (llvm-mc's printInsts); another warning goes with an instruction that it writes.
_INVALID = "invalid instruction encoding"
# The column of byte i of a line [0x.. 0x.. ...]: the bracket, then five characters a byte.
_FIRST_COLUMN = 2
_BYTE_COLUMNS = 5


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

    def run(self, arguments: list[str], text: str) -> tuple[str, str]:
        result = subprocess.run(
            [str(self.mc), "--triple=bedrock", f"-mattr={self.attributes}", "-show-encoding", *arguments],
            input=text,
            capture_output=True,
            text=True,
            check=False,
        )
        return result.stdout, result.stderr

    def disassemble(self, streams: list[bytes]) -> list[Written | None]:
        """The first instruction that llvm-mc reads from each stream, or None when it rejects byte 0.

        Each stream is a line of its own and an atomic block: a rejection ends the block, and after an instruction
        llvm-mc reads the bytes left in the block. The instructions of a line are those whose lengths add up to the
        length of the line or to the column of the line's rejection.
        """
        text = "".join("[" + " ".join(f"0x{byte:02x}" for byte in stream) + "]\n" for stream in streams)
        stdout, stderr = self.run(["--disassemble", "-show-inst"], text)
        rejected: set[tuple[int, int]] = set()
        for line, column, message in _WARNING.findall(stderr):
            if message == _INVALID:
                rejected.add((int(line), int(column)))
        if _ERROR.search(stderr):
            raise AssertionError(stderr)
        written = iter(_written(stdout))
        results: list[Written | None] = []
        for number, stream in enumerate(streams, 1):
            if (number, _FIRST_COLUMN) in rejected:
                results.append(None)
                continue
            first = next(written)
            results.append(first)
            at = first.length
            while at < len(stream) and (number, _FIRST_COLUMN + _BYTE_COLUMNS * at) not in rejected:
                at += next(written).length
            if at > len(stream):
                raise AssertionError(f"llvm-mc wrote instructions longer than line {number} [{stream.hex(' ')}]")
        if next(written, None) is not None:
            raise AssertionError("llvm-mc wrote more instructions than the lines hold")
        return results

    def assemble(self, lines: list[str]) -> list[Written | str]:
        """The instruction that llvm-mc assembles from each line, or its error."""
        stdout, stderr = self.run(["-show-inst"], "".join(f"{line}\n" for line in lines))
        errors: dict[int, str] = {}
        for line, _, message in _ERROR.findall(stderr):
            errors.setdefault(int(line), message)
        written = iter(_written(stdout, mcinst=False))
        results: list[Written | str] = [
            errors[number] if number in errors else next(written) for number in range(1, len(lines) + 1)
        ]
        if next(written, None) is not None:
            raise AssertionError("llvm-mc wrote more instructions than the lines hold")
        return results


def _written(stdout: str, mcinst: bool = True) -> Iterator[Written]:
    """Each instruction that llvm-mc wrote with -show-encoding -show-inst, in order."""
    for block in re.split(r"\n(?=\t)", "\n" + stdout):
        if not block.startswith("\t") or "; encoding: [" not in block:
            continue
        head = block.splitlines()[0]
        line = head[: head.index("; encoding:")].strip()
        encoding = re.search(r"; encoding: \[([^\]]*)\]", head)
        assert encoding is not None, block
        entries = encoding.group(1).split(",")
        data = bytes(int(entry, 16) for entry in entries) if all(e.startswith("0x") for e in entries) else None
        instruction = None
        if mcinst:
            tokens = _MC_TOKEN.findall(block[block.index("<MCInst") :])
            instruction, rest = _mc_instruction(tokens)
            assert not rest, rest
        yield Written(line, instruction, len(entries), data)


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


# The comparison.


@dataclass(frozen=True)
class Compared:
    """What each decoder read from a case, and the line that LLVM wrote for it."""

    case: Case
    sail: Result
    llvm: Result
    line: str | None

    @property
    def shown(self) -> str:
        return self.case.stream.hex(" ")

    @property
    def alike(self) -> bool:
        return isinstance(self.sail, Read) and self.sail == self.llvm


class Comparison:
    """Both decoders' results for the cases of each instruction, made once per test run for all of its workers."""

    def __init__(
        self,
        spec: IsaSpec,
        instructions: list[Instruction],
        sail: Callable[[], SailDecoder],
        llvm: Llvm,
        tmp_path_factory: pytest.TempPathFactory,
    ) -> None:
        (self.table,) = [entity for entity in spec.registry if isinstance(entity, OpcodeSpaceTable)]
        self.instructions = instructions
        self.cases = Cases(spec, self.table, instructions)
        self.normal = Normal(spec, instructions)
        self.sail = sail
        self.llvm = llvm
        self.tmp_path_factory = tmp_path_factory

    def of(self, name: str) -> list[Compared]:
        (instruction,) = [found for found in self.instructions if found.name == name]
        return self.kept(f"decoded-{name}", lambda: list(self.cases.of(instruction)))

    def unassigned(self) -> list[Compared]:
        return self.kept("decoded-unassigned", lambda: list(self.cases.unassigned()))

    def kept(self, key: str, cases: Callable[[], list[Case]]) -> list[Compared]:
        def build(directory: Path) -> None:
            (directory / "compared.pickle").write_bytes(pickle.dumps(self.compare(cases())))

        directory = once(self.tmp_path_factory, key, build)
        compared: list[Compared] = pickle.loads((directory / "compared.pickle").read_bytes())
        return compared

    def compare(self, chosen: list[Case]) -> list[Compared]:
        sail_values = self.sail().decode(chosen)
        disassembled = self.llvm.disassemble([case.stream for case in chosen])
        compared = []
        for case, sail_value, found in zip(chosen, sail_values, disassembled, strict=True):
            sail = self.normal.sail(sail_value)
            if found is None:
                compared.append(Compared(case, sail, None, None))
                continue
            read = self.normal.llvm(found.instruction, found.length, self.llvm.names, self.llvm.rows)
            compared.append(Compared(case, sail, read, found.line))
        return compared


def _disagreements(compared: list[Compared]) -> list[str]:
    """One line for each case that the two decoders read differently, that both read as another form than the one it
    came from, or that both read although no form matches it.
    """
    lines = []
    for found in compared:
        case, sail = found.case, found.sail
        if sail != found.llvm:
            lines.append(f"{case.covers} [{found.shown}]: Sail {sail}, LLVM {found.llvm}")
        elif case.form is not None and not (isinstance(sail, Read) and (sail.instruction, sail.form) == case.form):
            lines.append(f"{case.covers} [{found.shown}]: both read {sail}, not {case.form}")
        elif case.unassigned and sail is not None:
            lines.append(f"{case.covers} [{found.shown}]: both read {sail}")
    return lines


def _reassembled(llvm: Llvm, compared: list[Compared]) -> list[str]:
    """One line for each line that LLVM wrote for an encoding that both decoders read alike and that does not assemble
    back to the same instruction, operand values and length (see the module docstring).
    """
    alike = [found for found in compared if found.alike and found.line is not None]
    assembled = llvm.assemble([found.line for found in alike if found.line is not None])
    known = [written for written in assembled if isinstance(written, Written) and written.data is not None]
    again = iter(llvm.disassemble([written.data for written in known if written.data is not None]))
    lines = []
    for found, written in zip(alike, assembled, strict=True):
        line, read = found.line, found.llvm
        assert line is not None and isinstance(read, Read)
        where = f"{found.case.covers} [{found.shown}]: {line!r}"
        if isinstance(written, str):
            lines.append(f"{where} does not assemble: {written}")
            continue
        if written.data is None:
            text, encoded = written.line, "a fixup"
        else:
            back = next(again)
            text, encoded = (None if back is None else back.line), written.data.hex(" ")
        if text is None or _values(text) != _values(line):
            lines.append(f"{where} assembles to [{encoded}], which reads {text!r}")
        elif line.startswith("LEN ") and written.length != read.length:
            lines.append(f"{where} assembles to {written.length} bytes [{encoded}], not {read.length}")
        elif not line.startswith("LEN ") and written.length > read.length:
            lines.append(f"{where} assembles to {written.length} bytes [{encoded}], more than {read.length}")
    return lines


# An integer literal: not part of a name, of a floating constant, or of the encoding after a "!".
_INTEGER = re.compile(r"(?<![\w.!])-?(?:0x[0-9A-Fa-f]+|\d+)(?![\w.])")


def _values(line: str) -> str:
    """The line with each displacement of 0 at the end of an address left out and each integer literal written as its
    value at 64 bits.
    """
    line = re.sub(r" \+ 0\]", "]", line)
    return _INTEGER.sub(lambda found: str(int(found.group(), 0) & MASK), line)


def _report(lines: list[str], count: int) -> str:
    shown = "\n".join(lines[:40])
    return f"{len(lines)} of {count} encodings disagree:\n{shown}"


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
def instructions(spec: IsaSpec) -> list[Instruction]:
    return [entity for entity in spec.registry if isinstance(entity, Instruction) and entity.name in LISTED]


@pytest.fixture(scope="module")
def members(spec_root: Path) -> list[str]:
    """The instruction member directories that the list files name: the Sail model holds these, as the LLVM build
    does.
    """
    yaml = YAML(typ="safe")
    return [
        member.name
        for _, member in instruction_directories(spec_root / "isa")
        if yaml.load(member / DECLARATION)["name"] in LISTED
    ]


def _requirements(instructions: list[Instruction]) -> list[Any]:
    found = {
        field.path: field for instruction in instructions for form in instruction.forms for field in form.requirements
    }
    return [found[path] for path in sorted(found)]


@pytest.fixture(scope="module")
def comparison(
    spec: IsaSpec,
    instructions: list[Instruction],
    members: list[str],
    shared_tree: Any,
    llvm_build: Path,
    tmp_path_factory: pytest.TempPathFactory,
) -> Iterator[Comparison]:
    (table,) = [entity for entity in spec.registry if isinstance(entity, OpcodeSpaceTable)]
    requirements = _requirements(instructions)
    setup = "".join(f"  {cpuid.predicate(spec, field).replace(' == ', ' = ')};\n" for field in requirements)
    decoders: list[SailDecoder] = []

    def sail() -> SailDecoder:
        """The interpreter of this worker, opened when a case first needs it."""
        if not decoders:
            tree = shared_tree(members)
            decoders.append(SailDecoder(tree.files, tree.z3_memo, setup, table))
        return decoders[0]

    # The LLVM feature of a required CPUID field is the field's identity (BedrockGenFeatures.td).
    llvm = Llvm(llvm_build, [field.identity.lower().replace("_", "-") for field in requirements])
    yield Comparison(spec, instructions, sail, llvm, tmp_path_factory)
    for decoder in decoders:
        decoder.close()


@pytest.mark.parametrize("name", LISTED)
def test_both_decoders_read_each_encoding_of_the_instruction_alike(comparison: Comparison, name: str) -> None:
    compared = comparison.of(name)
    lines = _disagreements(compared)
    assert not lines, _report(lines, len(compared))


@pytest.mark.parametrize("name", LISTED)
def test_each_line_that_the_disassembler_writes_assembles_back(comparison: Comparison, name: str) -> None:
    compared = comparison.of(name)
    assert any(found.alike for found in compared), f"the two decoders read no encoding of {name} alike"
    lines = _reassembled(comparison.llvm, compared)
    assert not lines, _report(lines, sum(found.alike for found in compared))


def test_both_decoders_reject_unassigned_opcode_values(comparison: Comparison) -> None:
    compared = comparison.unassigned()
    assert compared
    lines = _disagreements(compared)
    assert not lines, _report(lines, len(compared))
