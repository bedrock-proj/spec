"""The disassembler of the LLVM build that BEDROCK_LLVM_BUILD names (llvm-mc --disassemble -show-inst) reads each
encoding as the declarations give it, and the line that it writes assembles back.

The encodings come from the declarations: the bit pattern of each form variant with its fields filled in, the forms of
the profile of each EA operand, and payloads of each declared width, laid out as the Encoding chapter gives (Instruction
Record, Payload Order, Bit and Byte Order). Each result becomes one shape, the instruction, the form, the value of each
operand and the encoded length, or a rejection. The declarations explain every result: the baseline encoding of each
form reads as that form, and an opcode value that no form matches is a rejection. The cases cover every instruction
that the list files name.

Coverage. The disassembler reads a field from its own run of header bits (Bit and Byte Order section), and only the EA
field selects what follows the header, so the value of one field does not change how another field is read. Each field
therefore goes through its values while the other fields hold a baseline value that the declaration allows, one field
at a time. The product of every field's values (ADD <ea>, Rn has 4 * 16 * 128 combinations before its payloads) would
multiply the cases without reading any field another way. The baseline gives the operands of an overlap (Restrictions,
Operand overlap) different registers, and the operands of a sum (Restrictions, Operand sum) values whose sum is less
than the limit. The fields that LLVM splits into records, the size field and a table field in the mnemonic or in a
/name suffix, and the instruction after the instruction, which decides whether the repeat takes it, go
through their combinations, since each combination is a record of its own. A field of at most 8 bits takes every value,
the values that the declaration does not allow included; a wider field and a payload take 0, both ends of the signed
and the unsigned range and one value between. A payload whose operand allows only some values (a table's rows) takes,
besides, every value when it is at most 8 bits wide, and otherwise both ends of each run of allowed values and the
value just outside each end.

A register field, of the instruction or of an EA form, takes both ends and the middle of the values that select a
register of its group, both ends and the middle of the values that select none, and the value of each field that an
overlap pairs it with. The disassembler reads a register field as an index into the group's registers, so the values
between the ends read the same way; every value of every register field would make three quarters of the cases and
keep the run from finishing in the time of a CI job.

An EA field takes every compact value, every extended form after every escape of its descriptor length, the register
field values above for each register field of an extended form, a sample of the descriptors that no form matches, and
every payload value of every compact encoding with a payload. The value of an immediate payload is its value at the
width of the operand (U-280), so the payload values of an immediate form also go with each value of the size field. A
descriptor that a form matches is read through that form, and the descriptors that no form matches take one rejection,
so a sample covers them at every descriptor length. An extended framing also takes a padded length, a length one byte
short of the required length, a length shorter than the opcode space and each invalid value of the length field. The
required length of an EA choice depends on its form and its payload width, not on its register values, so one byte
short is taken once for each extended EA form and each compact encoding with a payload.

Assembling back. The line that the disassembler writes for each
encoding that it reads goes back to the assembler. Disassembling the bytes that the assembler writes
must give the same line, the same instruction with the same operand values. Two lines write the same values when they
differ only in a displacement of 0, which a line can leave out (Instruction Statements section; the assembler may
encode [R1 + 0] with a form without a displacement, which the disassembler writes [R1]), or in the literal of an
integer, when both literals give the same value at 64 bits (0x0 and 0, -1 and 0xffffffffffffffff). The Assembly Length
section of the Encoding chapter decides the length. A line with LEN n gives n bytes. A line without it gives the
encoding with the shortest required length (U-279), so the length is at most the length that the line was read from; it
is shorter when another form encodes the line in fewer bytes. A payload that a fixup fills has no bytes until an object
file is written, which the target does not write yet, so for such a line the assembler's own line and length stand for
the bytes.

llvm-mc reads many encodings at a time: one input with one encoding to a line, each line an atomic block so that a
rejection ends the line.
"""

from __future__ import annotations

import itertools
import random
import re
import subprocess
from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any, TypeGuard

import pytest
from ruamel.yaml import YAML

from bedrock.declaration.key import Pattern
from bedrock.declaration.specification import read_listing
from bedrock.ea.form import Form as EaForm
from bedrock.ea.form.compact import CompactEncoding, CompactForm
from bedrock.ea.form.extended import ExtendedForm
from bedrock.ea.profile import Profile
from bedrock.instruction import Instruction
from bedrock.instruction.encoding import fill_pattern
from bedrock.instruction.form import InstructionForm, Variant
from bedrock.instruction.operand import Operand
from bedrock.instruction.operand.ea import EaOperand
from bedrock.instruction.operand.fixed.size import FixedSizeOperand
from bedrock.instruction.operand.next import NextInstructionOperand
from bedrock.instruction.operand.register import RegisterOperand
from bedrock.instruction.operand.register.pair import RegisterPairOperand
from bedrock.instruction.operand.size import SizeOperand
from bedrock.instruction.operand.table import TableOperand
from bedrock.instruction.syntax import SyntaxPlace
from bedrock.opcode_space import OpcodeSpace
from bedrock.register.group import RegisterGroup
from bedrock.size import BYTE
from bedrock.specification import Isa, load_isa
from bedrock.tablegen.declaration.entity import identifier
from bedrock.tablegen.instruction.operand import kind

pytestmark = pytest.mark.llvm

SPEC_ROOT = Path(__file__).resolve().parents[4]
LISTING = "instruction.yaml"


def _listed() -> list[str]:
    """The names of the instructions that the list files of the ISA and of its listed extensions name."""
    units = ["isa", *(f"isa/extensions/{slug}" for slug in read_listing(SPEC_ROOT, "isa/extensions/extension.yaml"))]
    yaml = YAML(typ="safe")
    return sorted(
        str(yaml.load(SPEC_ROOT / unit / "instructions" / member / LISTING)["name"])
        for unit in units
        if (SPEC_ROOT / unit / "instructions" / LISTING).is_file()
        for member in read_listing(SPEC_ROOT, f"{unit}/instructions/{LISTING}")
    )


# The instructions that the list files name, which the cases cover.
LISTED = _listed()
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


# What the disassembler read.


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
    """An instruction that the disassembler read. A body (the instruction after a repeat) has length 0; the length of
    the instruction that holds it counts both.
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
    # The instruction and form that the disassembler must read, for an encoding whose every value the declaration
    # allows.
    form: tuple[str, int] | None = None
    # The disassembler must reject it: no form matches its opcode value.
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
    return value.to_bytes(bits // BYTE, "little") if bits else b""


def _fixed_value(pattern: Pattern) -> int:
    return pattern.fixed_mask_and_value()[1]


def _matches(value: int, pattern: Pattern) -> bool:
    mask, fixed = pattern.fixed_mask_and_value()
    return value & mask == fixed


def _selected(group: RegisterGroup, width: int, per_value: int = 1) -> frozenset[int]:
    """The values of a width-bit register field that select registers of group, per_value registers each."""
    encodings = {register.encoding for register in group.members if register.encoding is not None}
    return frozenset(
        value for value in range(1 << width) if all(value * per_value + k in encodings for k in range(per_value))
    )


def _restricted(operand: Operand, bits: int, where: str, address_bits: int) -> frozenset[int] | None:
    """The values of a field or payload of bits bits that the declaration allows for operand, or None for every
    value: a register field's values that select registers of its group, a table's or size set's rows narrowed by the
    operand's allowed or excluded values, an EA field's compact values but those of its excluded compact forms (whose
    payloads address_bits sizes), and an immediate's allowed or excluded values.
    """
    if isinstance(operand, RegisterOperand):
        return _selected(operand.group.target, bits, operand.SELECTOR_PER_VALUE)
    if isinstance(operand, EaOperand):
        removed = {
            value
            for excluded in operand.exclude
            if isinstance(form := excluded.target, CompactForm)
            for found in form.encodings(address_bits)
            for value in range(1 << bits)
            if _matches(value, found.pattern)
        }
        return frozenset(range(1 << bits)) - removed if removed else None
    found = operand.allowed_encodings(bits, where)
    if found is None and isinstance(operand, (SizeOperand, TableOperand)):
        return frozenset(operand.table.target.values.values())
    return None if found is None else frozenset(value & ((1 << bits) - 1) for value in found)


def _allowed(operand: Operand, bits: int, where: str, address_bits: int) -> list[int]:
    found = _restricted(operand, bits, where, address_bits)
    return list(range(1 << bits)) if found is None else sorted(found)


def _middle(values: list[int]) -> int:
    return values[len(values) // 2]


def _ends(values: list[int]) -> set[int]:
    """Both ends and the middle of values."""
    return {values[0], _middle(values), values[-1]} if values else set()


def _register_domain(allowed: Iterable[int], bits: int, partners: Iterable[int] = ()) -> list[int]:
    """The values that a register field takes (see the module docstring)."""
    taken = set(allowed)
    chosen = _ends(sorted(taken)) | _ends([value for value in range(1 << bits) if value not in taken])
    return sorted(chosen | set(partners))


def _payload_domain(operand: Operand, bits: int, where: str, address_bits: int) -> list[int]:
    """The values that a payload takes (see the module docstring)."""
    found = _restricted(operand, bits, where, address_bits)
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


def _payload_baseline(operand: Operand, bits: int, where: str, address_bits: int) -> int:
    found = _restricted(operand, bits, where, address_bits)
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


class ProfileCases:
    """The encodings of an EA profile's forms, whose payloads address_bits sizes."""

    def __init__(self, profile: Profile, address_bits: int) -> None:
        self.profile = profile
        self.bits = profile.compact_bits
        self.compact: list[tuple[CompactForm[Any, Any], CompactEncoding[Any, Any]]] = [
            (form, found)
            for form in profile.all_forms
            if isinstance(form, CompactForm)
            for found in form.encodings(address_bits)
        ]
        self.extended = [form for form in profile.all_forms if isinstance(form, ExtendedForm)]

    def match(self, value: int) -> tuple[CompactForm[Any, Any], CompactEncoding[Any, Any]] | None:
        for form, found in self.compact:
            if _matches(value, found.pattern):
                return form, found
        return None

    def escapes(self, length: int) -> list[CompactEncoding[Any, Any]]:
        return [found for form, found in self.compact if form.descriptor_bytes(found.variant) == length]

    def compact_value(self, form: CompactForm[Any, Any], found: CompactEncoding[Any, Any]) -> int:
        return fill_pattern(found.pattern, _registers(form, found.pattern))

    def descriptor(self, form: ExtendedForm, registers: dict[str, int]) -> bytes:
        return fill_pattern(form.encoding, registers).to_bytes(form.descriptor_length(), "big")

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
        length = form.descriptor_bytes(encoding.variant)
        chosen = descriptor if descriptor is not None else self.baseline_descriptor(length)
        payload_bytes = _little(payload & ((1 << bits) - 1), bits)
        return EaChoice(value, chosen, payload_bytes, covers or f"{form.identity} compact {value:#04x}", short)

    def baseline(self, allowed: list[int]) -> EaChoice:
        """The middle compact value that the operand allows among those of a form without a payload or descriptor."""
        plain = []
        for value in allowed:
            found = self.match(value)
            if found is not None and found[1].payload is None and not found[0].descriptor_bytes(found[1].variant):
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
                    yield replace(choice, immediate=form.YIELDS_VALUE)
        for extended in self.extended:
            length = extended.descriptor_length()
            registers = _registers(extended, extended.encoding)
            for number, escape in enumerate(self.escapes(length)):
                descriptor = self.descriptor(extended, registers)
                yield self.choice(
                    _fixed_value(escape.pattern), descriptor=descriptor, covers=extended.identity, short=number == 0
                )
            escape_value = _fixed_value(self.escapes(length)[0].pattern)
            for letter, field in extended.register_fields().items():
                width = extended.encoding.single_run(letter).width
                for register in _register_domain(_selected(field.group.target, width), width):
                    descriptor = self.descriptor(extended, {**registers, letter: register})
                    yield self.choice(
                        escape_value, descriptor=descriptor, covers=f"{extended.identity} {letter}={register}"
                    )
        for length in sorted({length for form, _ in self.compact for length in form.escape_lengths()}):
            escape_value = _fixed_value(self.escapes(length)[0].pattern)
            for descriptor in self.descriptor_sample(length):
                yield self.choice(escape_value, descriptor=descriptor, covers=f"descriptor {descriptor.hex()}")

    def descriptor_sample(self, length: int) -> list[bytes]:
        """A sample of the descriptors of length bytes that no form matches."""
        forms = [form.encoding for form in self.extended if form.descriptor_length() == length]
        free = [value for value in range(1 << (BYTE * length)) if not any(_matches(value, found) for found in forms)]
        return [free[index * len(free) // SAMPLES].to_bytes(length, "big") for index in range(min(SAMPLES, len(free)))]


def _registers(form: EaForm, pattern: Pattern) -> dict[str, int]:
    """The middle register of each register field of an EA form's pattern."""
    return {
        letter: _middle(sorted(_selected(field.group.target, pattern.single_run(letter).width)))
        for letter, field in form.register_fields().items()
    }


def _splits(operand: Operand) -> TypeGuard[SizeOperand | TableOperand]:
    """LLVM writes the value of the operand into the record's mnemonic and so makes a record for each value."""
    return isinstance(operand, SizeOperand) or (
        isinstance(operand, TableOperand) and operand.syntax_place in SPLIT_PLACES
    )


# Operand overlaps (Restrictions, Operand overlap): two operands whose register fields select the same register.


def _overlap_fields(form: InstructionForm, operand: Operand) -> list[tuple[RegisterGroup, str, int]]:
    """(group, letter, registers per field value) of each register field that the operand names; an operand made of
    other operands names the register fields of its parts.
    """
    letters = {found.name: letter for letter, found in form.fields.items()}
    return [
        (part.group.target, letters[part.name], part.SELECTOR_PER_VALUE)
        for part in kind(operand).parts(operand)
        if isinstance(part, RegisterOperand) and part.name in letters
    ]


def _same_register(first: int, first_per: int, second: int, second_per: int) -> bool:
    """Two field values select a register in common."""
    return first * first_per <= second * second_per + second_per - 1 and (
        second * second_per <= first * first_per + first_per - 1
    )


def _overlapping(form: InstructionForm) -> Iterator[tuple[str, int, str, int]]:
    """(letter, per value, letter, per value) of each pair of register fields of one group that an overlap pairs."""
    for overlap in form.overlaps:
        first, second = (form.operands_by_name[name] for name in overlap.operands)
        for a_group, a, a_per in _overlap_fields(form, first):
            for b_group, b, b_per in _overlap_fields(form, second):
                if a_group is b_group:
                    yield a, a_per, b, b_per


class Encoder:
    """The bytes of a form variant from its field values, EA choices and payload values."""

    def __init__(self, table: OpcodeSpace) -> None:
        self.table = table

    def encode(
        self,
        form: InstructionForm,
        variant: Variant,
        fields: dict[str, int],
        eas: dict[str, EaChoice],
        payloads: dict[str, int],
        length: Callable[[int], int] | None = None,
        length_value: int | None = None,
    ) -> bytes | None:
        """length gives the encoded length from the required length, None for a length that the length field cannot
        give; length_value is a length field value instead.

        The header holds the framing and the variant's fields, most significant bit first; after it come the
        descriptors of the EA operands, then their payloads, then the form's payloads, each payload least significant
        byte first (Payload Order).
        """
        space = form.opcode_space.target
        record = form.record(variant)
        order = [found.letter for found in record.eas]
        tail = b"".join(eas[letter].descriptor for letter in order)
        tail += b"".join(eas[letter].payload for letter in order)
        tail += b"".join(
            _little(payloads[payload.operand.name] & ((1 << payload.bits) - 1), payload.bits)
            for payload in record.payloads
        )
        values = {**fields, **{letter: choice.compact for letter, choice in eas.items()}}
        required = space.bytes + len(tail)
        extended = self.table.extended(space)
        framing = space.framing
        encoded = required
        if extended:
            encoded = length(required) if length is not None else min(required, self.table.max_length)
            if not self.table.length.base <= encoded <= self.table.max_length:
                return None
            if length_value is None:
                framing = self.table.framing(space, encoded)
            else:
                framing = space.framing.with_value(self.table.length.field, length_value)
        header = fill_pattern(framing, {}) << space.bits | fill_pattern(variant.encoding, values)
        data = header.to_bytes(space.bytes, "big") + tail
        return data[:encoded].ljust(encoded, bytes([PADDING])) if extended else data


def _bits(text: str) -> bytes:
    return int(text, 2).to_bytes(len(text) // BYTE, "big")


def _short(required: int) -> int:
    return required - 1


class Cases:
    """The encodings of each form of an instruction (see the module docstring for what they cover)."""

    def __init__(self, isa: Isa, instructions: list[Instruction]) -> None:
        self.isa = isa
        self.table = isa.opcode_space()
        self.encoder = Encoder(self.table)
        self.profiles: dict[str, ProfileCases] = {}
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

    def profile(self, operand: EaOperand) -> ProfileCases:
        found = operand.profile.target
        if str(found.path) not in self.profiles:
            self.profiles[str(found.path)] = ProfileCases(found, self.isa.address_bits)
        return self.profiles[str(found.path)]

    def where(self, instruction: Instruction, form: InstructionForm) -> str:
        return f"{instruction.path} form {instruction.forms.index(form)}"

    def allowed(self, instruction: Instruction, form: InstructionForm, variant: Variant) -> dict[str, list[int]]:
        where = self.where(instruction, form)
        return {
            letter: _allowed(operand, variant.encoding.single_run(letter).width, where, self.isa.address_bits)
            for letter, operand in form.fields.items()
        }

    def baselines(
        self, instruction: Instruction, form: InstructionForm, variant: Variant
    ) -> tuple[dict[str, int], dict[str, EaChoice], dict[str, int]]:
        where = self.where(instruction, form)
        allowed = self.allowed(instruction, form, variant)
        fields: dict[str, int] = {}
        eas: dict[str, EaChoice] = {}
        for letter, operand in form.fields.items():
            if isinstance(operand, EaOperand):
                eas[letter] = self.profile(operand).baseline(allowed[letter])
            else:
                fields[letter] = _middle(allowed[letter])
        for a, a_per, b, b_per in _overlapping(form):
            if _same_register(fields[a], a_per, fields[b], b_per):
                ordered = sorted(allowed[b], key=lambda value: abs(value - fields[b]))
                fields[b] = next(value for value in ordered if not _same_register(fields[a], a_per, value, b_per))
        letters = {operand.name: letter for letter, operand in form.fields.items()}
        for limit in form.sums:
            a, b = (letters[name] for name in limit.operands)
            size = form.operands_by_name[limit.below]
            if isinstance(size, FixedSizeOperand):
                bits = size.target.target.bits
            else:
                assert isinstance(size, SizeOperand)
                (row,) = [row for row in size.table.target.rows if row.value == fields[letters[size.name]]]
                bits = row.size.target.bits
            if fields[a] + fields[b] >= bits:
                fields[a] = (bits - 1) // 2
                fields[b] = bits - 1 - fields[a]
        payloads = {
            name: _payload_baseline(operand, variant.bits[name], where, self.isa.address_bits)
            for name, operand in form.payload.items()
        }
        return fields, eas, payloads

    def baseline(self, instruction: Instruction, form: InstructionForm, variant: Variant) -> bytes:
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
        self, form: InstructionForm, variant: Variant, letter: str, allowed: list[int], fields: dict[str, int]
    ) -> list[int]:
        """The values that a field other than an EA field or a split field takes."""
        width = variant.encoding.single_run(letter).width
        if not isinstance(form.fields[letter], RegisterOperand):
            return _domain(width)
        partners = set()
        for a, a_per, b, b_per in _overlapping(form):
            if letter == b:
                partners.add(fields[a] * a_per // b_per)
            if letter == a:
                partners.add(fields[b] * b_per // a_per)
        return _register_domain(allowed, width, partners)

    def variant(
        self, instruction: Instruction, number: int, form: InstructionForm, variant_number: int, variant: Variant
    ) -> Iterator[Case | None]:
        """The cases of a variant; None for a length that the length field cannot give."""
        name = f"{instruction.name} form {number} variant {variant_number}"
        where = self.where(instruction, form)
        fields, eas, payloads = self.baselines(instruction, form, variant)
        allowed = self.allowed(instruction, form, variant)
        repeats = any(isinstance(operand, NextInstructionOperand) for operand in form.fixed.values())
        bodies = self.bodies if repeats else []
        body = bodies[0][1] if bodies else b""
        extended = self.table.extended(form.opcode_space.target)

        def case(
            covers: str,
            fields_: dict[str, int] | None = None,
            eas_: dict[str, EaChoice] | None = None,
            payloads_: dict[str, int] | None = None,
            body_: bytes | None = None,
            length: Callable[[int], int] | None = None,
            length_value: int | None = None,
        ) -> Case | None:
            data = self.encoder.encode(
                form,
                variant,
                {**fields, **(fields_ or {})},
                {**eas, **(eas_ or {})},
                payloads_ or payloads,
                length,
                length_value,
            )
            return None if data is None else Case(f"{name}: {covers}", data, body if body_ is None else body_)

        baseline = case("")
        assert baseline is not None
        yield Case(f"{name}: baseline", baseline.data, body, (instruction.identity, number))
        split = [letter for letter, operand in form.fields.items() if _splits(operand)]
        domains = [_domain(variant.encoding.single_run(letter).width) for letter in split]
        for values in itertools.product(*domains):
            chosen = dict(zip(split, values, strict=True))
            spelled = ", ".join(f"{letter}={value}" for letter, value in chosen.items())
            if not bodies:
                yield case(spelled, chosen)
            for body_name, body_data in bodies:
                yield case(f"{spelled}, body {body_name}", chosen, body_=body_data)
        for letter, operand in form.fields.items():
            if letter in split or isinstance(operand, EaOperand):
                continue
            for value in self.domain(form, variant, letter, allowed[letter], fields):
                yield case(f"{letter}={value}", {letter: value})
        sizes = [found for found in split if isinstance(form.fields[found], SizeOperand)]
        for letter, operand in form.fields.items():
            if not isinstance(operand, EaOperand):
                continue
            for choice in self.profile(operand).cases():
                yield case(f"{letter}: {choice.covers}", eas_={letter: choice})
                if extended and choice.short:
                    yield case(f"{letter}: {choice.covers}, one byte short", eas_={letter: choice}, length=_short)
            for choice in self.profile(operand).cases():
                if not choice.immediate:
                    continue
                for size in sizes:
                    for value in _domain(variant.encoding.single_run(size).width):
                        if value != fields[size]:
                            yield case(f"{size}={value}, {letter}: {choice.covers}", {size: value}, {letter: choice})
        for payload_name, payload in form.payload.items():
            for value in _payload_domain(payload, variant.bits[payload_name], where, self.isa.address_bits):
                yield case(f"{payload_name}={value:#x}", payloads_={**payloads, payload_name: value})
        if extended:
            space = form.opcode_space.target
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
        taken: dict[str, list[Pattern]] = {}
        for entity in self.isa.instructions():
            for form in entity.forms:
                patterns = taken.setdefault(form.opcode_space.target.identity, [])
                patterns.extend(variant.encoding for variant in form.variants)
        generator = random.Random(SEED)
        for space in self.table.spaces:
            if space.custom:
                continue
            patterns = taken.get(space.identity, [])
            found: set[int] = set()
            for _ in range(1 << 16):
                if len(found) == SAMPLES:
                    break
                value = generator.getrandbits(space.bits)
                if space.classes:
                    row = generator.choice(space.classes)
                    rest = space.bits - self.table.class_bits
                    value = generator.randint(row.start, row.end) << rest | value & ((1 << rest) - 1)
                if not any(_matches(value, pattern) for pattern in patterns):
                    found.add(value)
            for value in sorted(found):
                framing = self.table.framing(space, space.bytes)
                data = _bits(framing.bits + format(value, f"0{space.bits}b"))
                yield Case(f"{space.identity} unassigned {value:#x}", data, unassigned=True)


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
class McInst:
    """An MCInst that llvm-mc wrote: its opcode number, its record name when written, and its operands. An operand is
    an immediate (int), a register name (str, empty for no register) or an instruction (McInst).
    """

    number: int
    name: str | None
    operands: tuple[int | str | McInst, ...]


@dataclass(frozen=True)
class Written:
    """An instruction that llvm-mc wrote: its line, its MCInst, its encoded length and its bytes. A payload that a
    fixup fills leaves the bytes unknown (None).
    """

    line: str
    instruction: McInst | None
    length: int
    data: bytes | None


_LLVM_UPDATES = {"EANoUpdate": "none", "EAPostIncrement": "post_inc", "EAPreDecrement": "pre_dec"}
_ROW = re.compile(r'\{ \d+ /\* "(\w+)" \*/, \d+ /\* "(\w+)" \*/, (.*?) \}, // (\d+)')
# The columns of an EA encoding row after its profile and form (BedrockEAEncoding in the target's BedrockClasses.td).
_PAYLOAD_BITS_COLUMN = 6
_BASE_UPDATE_COLUMN = 15
_INDEX_UPDATE_COLUMN = 19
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
        text = path.read_text(encoding="utf-8")
        start = text.index("BedrockEAEncodings[] = {")
        rows: list[EaRow] = []
        for found in _ROW.finditer(text[start : text.index("};", start)]):
            columns = [column.strip() for column in found.group(3).split(",")]
            assert int(found.group(4)) == len(rows)
            rows.append(
                EaRow(
                    found.group(1),
                    found.group(2),
                    int(columns[_PAYLOAD_BITS_COLUMN], 0),
                    _LLVM_UPDATES[columns[_BASE_UPDATE_COLUMN]],
                    _LLVM_UPDATES[columns[_INDEX_UPDATE_COLUMN]],
                )
            )
        return rows

    @staticmethod
    def _names(path: Path) -> dict[int, str]:
        text = path.read_text(encoding="utf-8")
        return {int(number): name for name, number in re.findall(r"^\s+(\w+)\s+= (\d+),", text, re.M)}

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


def _mc_instruction(tokens: list[tuple[str, ...]]) -> tuple[McInst, list[tuple[str, ...]]]:
    """The MCInst at the start of tokens, and the tokens after it."""
    number, name = tokens[0][0], tokens[0][1]
    operands: list[int | str | McInst] = []
    rest = tokens[1:]
    while True:
        _, _, register, immediate, inst, _, end = rest[0]
        rest = rest[1:]
        if end:
            return McInst(int(number), name or None, tuple(operands)), rest
        if inst:
            inner, rest = _mc_instruction(rest)
            assert rest[0][5], rest[0]
            rest = rest[1:]
            operands.append(inner)
        elif immediate:
            operands.append(int(immediate))
        else:
            operands.append(register)


# The shape of what the disassembler read.


class Normal:
    """The shape of what the disassembler read, from the declarations of the instructions that the list files name."""

    def __init__(self, isa: Isa, instructions: list[Instruction]) -> None:
        self.isa = isa
        self.instructions = {identifier(instruction.identity): instruction for instruction in instructions}
        self.forms = {
            (identifier(profile.identity), form.identity): form
            for profile in isa.all(Profile)
            for form in profile.all_forms
        }

    def record(self, name: str) -> tuple[Instruction, int, dict[str, object]]:
        """The instruction of an LLVM record, its form, and the values of the operands that split the form into
        records: `<instruction>_<form>_<variant>`, then the size and the tables that the mnemonic spells, in the
        form's operand order.
        """
        prefix = max((found for found in self.instructions if name.startswith(found + "_")), key=len)
        instruction = self.instructions[prefix]
        parts = name[len(prefix) + 1 :].split("_", 2)
        form_number, rest = parts[0], parts[2] if len(parts) == 3 else ""
        form = instruction.forms[int(form_number)]
        values: dict[str, object] = {}
        for operand in form.operands_by_name.values():
            if not (_splits(operand) or isinstance(operand, FixedSizeOperand)):
                continue
            spelled = _spellings(operand)
            found = max((text for text in spelled if rest == text or rest.startswith(text + "_")), key=len)
            values[operand.name] = spelled[found]
            rest = rest[len(found) + 1 :]
        if rest:
            raise ValueError(f"{name} names {rest!r} after its split operands")
        return instruction, int(form_number), values

    def llvm(self, instruction: McInst, length: int, names: dict[int, str], rows: list[EaRow]) -> Result:
        try:
            return self._llvm(instruction, length, names, rows)
        except (ValueError, KeyError, IndexError, TypeError, AssertionError) as error:
            return f"unreadable LLVM result {instruction!r}: {error!r}"

    def _llvm(self, instruction: McInst, length: int, names: dict[int, str], rows: list[EaRow]) -> Read:
        declared, form_number, operands = self.record(instruction.name or names[instruction.number])
        form = declared.forms[form_number]
        queue = list(instruction.operands)
        for name in form.syntax_order:
            operand = form.operands_by_name[name]
            if operand.name in operands:
                continue
            if isinstance(operand, EaOperand):
                taken, queue = queue[:EA_SUB_OPERANDS], queue[EA_SUB_OPERANDS:]
                operands[operand.name] = self._llvm_ea(taken, rows)
                continue
            parts = kind(operand).parts(operand)
            if len(parts) != 1 or parts[0] is not operand:
                # An address is written as its parts, each an operand of the record (VGATHER).
                for part in parts:
                    value = queue.pop(0)
                    operands[part.name] = value & MASK if isinstance(value, int) else value
                operands[operand.name] = ()
                continue
            value = queue.pop(0)
            if isinstance(operand, NextInstructionOperand):
                assert isinstance(value, McInst), value
                operands[operand.name] = self._llvm(value, 0, names, rows)
            elif isinstance(operand, RegisterPairOperand):
                assert isinstance(value, str), value
                operands[operand.name] = _pair(operand, value)
            elif isinstance(operand, TableOperand):
                assert isinstance(value, int), value
                operands[operand.name] = _row_name(operand, value)
            elif isinstance(value, int):
                operands[operand.name] = value & MASK
            else:
                operands[operand.name] = value
        if queue:
            raise ValueError(f"operands {queue} are left over")
        return Read(declared.identity, form_number, tuple(sorted(operands.items())), length)

    def _llvm_ea(self, taken: list[int | str | McInst], rows: list[EaRow]) -> EaRead:
        selector, descriptor, segment, base, index, value = taken
        assert isinstance(selector, int) and isinstance(descriptor, int) and isinstance(value, int), taken
        assert isinstance(segment, str) and isinstance(base, str) and isinstance(index, str), taken
        compact = rows[selector]
        chosen = rows[descriptor] if descriptor >= 0 else compact
        address = self.forms[(compact.profile, chosen.form)].memory_address()
        # The segment of an EA operand counts when its form has a segment field; the default segment is no field's.
        has_segment = address is not None and address.segment_field is not None
        return EaRead(
            compact.profile,
            chosen.form,
            (segment or None) if has_segment else None,
            base or None,
            chosen.base_update,
            index or None,
            chosen.index_update,
            value & MASK,
            compact.payload_bits,
        )


def _spellings(operand: SizeOperand | TableOperand | FixedSizeOperand) -> dict[str, object]:
    """The record name spelling of each value of a split operand, and the value it stands for: a size's bits, or a
    table row's name.
    """
    if isinstance(operand, FixedSizeOperand):
        size = operand.target.target
        return {identifier(size.identity): size.bits}
    if isinstance(operand, SizeOperand):
        return {identifier(row.size.target.identity): row.size.target.bits for row in operand.table.target.rows}
    return {identifier(row.names()[0]): row.names()[0] for row in operand.table.target.rows}


def _row_name(operand: TableOperand, value: int) -> str:
    """The name of the table row whose value an operand of the record holds (FMOVCR's constant ID)."""
    row = operand.table.target.by_value(value)
    if row is None:
        raise ValueError(f"{operand.name} holds {value}, which is no row of {operand.table.target.path}")
    return row.names()[0]


def _pair(operand: RegisterPairOperand, name: str) -> tuple[str, str]:
    group = operand.group.target
    by_encoding = {register.encoding: register.identity for register in group.members}
    for index in range(len(group.members)):
        if identifier(group.pair_name(index)) == name:
            return by_encoding[2 * index], by_encoding[2 * index + 1]
    raise ValueError(f"{name} is not a pair of {group.path}")


# The disassembly.


@dataclass(frozen=True)
class Disassembled:
    """What the disassembler read from a case, and the line that it wrote for it."""

    case: Case
    llvm: Result
    line: str | None

    @property
    def shown(self) -> str:
        return self.case.stream.hex(" ")

    @property
    def read(self) -> bool:
        return isinstance(self.llvm, Read)


class Disassembly:
    """The disassembler's results for the cases of each instruction, made once per test process."""

    def __init__(self, isa: Isa, instructions: list[Instruction], llvm: Llvm) -> None:
        self.instructions = instructions
        self.cases = Cases(isa, instructions)
        self.normal = Normal(isa, instructions)
        self.llvm = llvm
        self.found: dict[str, list[Disassembled]] = {}

    def of(self, name: str) -> list[Disassembled]:
        (instruction,) = [found for found in self.instructions if found.name == name]
        return self.kept(f"decoded-{name}", lambda: list(self.cases.of(instruction)))

    def unassigned(self) -> list[Disassembled]:
        return self.kept("decoded-unassigned", lambda: list(self.cases.unassigned()))

    def kept(self, key: str, cases: Callable[[], list[Case]]) -> list[Disassembled]:
        if key not in self.found:
            self.found[key] = self.disassemble(cases())
        return self.found[key]

    def disassemble(self, chosen: list[Case]) -> list[Disassembled]:
        found = []
        for case, written in zip(chosen, self.llvm.disassemble([case.stream for case in chosen]), strict=True):
            if written is None:
                found.append(Disassembled(case, None, None))
                continue
            assert written.instruction is not None
            read = self.normal.llvm(written.instruction, written.length, self.llvm.names, self.llvm.rows)
            found.append(Disassembled(case, read, written.line))
        return found


def _misreads(disassembled: list[Disassembled]) -> list[str]:
    """One line for each case whose result the declarations do not explain, that the disassembler reads as another
    form than the one it came from, or that it reads although no form matches it.
    """
    lines = []
    for found in disassembled:
        case, read = found.case, found.llvm
        if isinstance(read, str):
            lines.append(f"{case.covers} [{found.shown}]: {read}")
        elif case.form is not None and not (isinstance(read, Read) and (read.instruction, read.form) == case.form):
            lines.append(f"{case.covers} [{found.shown}]: reads {read}, not {case.form}")
        elif case.unassigned and read is not None:
            lines.append(f"{case.covers} [{found.shown}]: reads {read}")
    return lines


def _reassembled(llvm: Llvm, disassembled: list[Disassembled]) -> list[str]:
    """One line for each line that the disassembler wrote and that does not assemble back to the same instruction,
    operand values and length (see the module docstring).
    """
    read = [found for found in disassembled if found.read and found.line is not None]
    assembled = llvm.assemble([found.line for found in read if found.line is not None])
    known = [written for written in assembled if isinstance(written, Written) and written.data is not None]
    again = iter(llvm.disassemble([written.data for written in known if written.data is not None]))
    lines = []
    for found, written in zip(read, assembled, strict=True):
        line, first = found.line, found.llvm
        assert line is not None and isinstance(first, Read)
        where = f"{found.case.covers} [{found.shown}]: {line!r}"
        if isinstance(written, str):
            lines.append(f"{where} does not assemble: {written}")
            continue
        text: str | None
        if written.data is None:
            text, encoded = written.line, "a fixup"
        else:
            back = next(again)
            text, encoded = (None if back is None else back.line), written.data.hex(" ")
        if text is None or _values(text) != _values(line):
            lines.append(f"{where} assembles to [{encoded}], which reads {text!r}")
        elif line.startswith("LEN ") and written.length != first.length:
            lines.append(f"{where} assembles to {written.length} bytes [{encoded}], not {first.length}")
        elif not line.startswith("LEN ") and written.length > first.length:
            lines.append(f"{where} assembles to {written.length} bytes [{encoded}], more than {first.length}")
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
    return f"{len(lines)} of {count} encodings fail:\n{shown}"


# The tests.


@pytest.fixture(scope="module")
def isa() -> Isa:
    """The declarations that the LLVM build's TableGen files come from: the list files' instructions only."""
    return load_isa(SPEC_ROOT)


@pytest.fixture(scope="module")
def instructions(isa: Isa) -> list[Instruction]:
    found = [instruction for instruction in isa.instructions() if instruction.name in LISTED]
    assert sorted(instruction.name for instruction in found) == LISTED
    return found


def _features(isa: Isa, instructions: list[Instruction]) -> list[str]:
    """The LLVM feature of each CPUID field that a form requires: the field's identity (BedrockGenFeatures.td)."""
    fields = {
        field.identity
        for instruction in instructions
        for form in instruction.forms
        for field in form.all_required_cpuid(isa.unit_of(instruction), instruction.required_cpuid)
    }
    return [identity.lower().replace("_", "-") for identity in sorted(fields)]


@pytest.fixture(scope="module")
def disassembly(isa: Isa, instructions: list[Instruction], llvm_build: Path) -> Disassembly:
    return Disassembly(isa, instructions, Llvm(llvm_build, _features(isa, instructions)))


@pytest.mark.parametrize("name", LISTED)
def test_the_disassembler_reads_each_encoding_of_the_instruction_as_the_declarations_give(
    disassembly: Disassembly, name: str
) -> None:
    disassembled = disassembly.of(name)
    lines = _misreads(disassembled)
    assert not lines, _report(lines, len(disassembled))


@pytest.mark.parametrize("name", LISTED)
def test_each_line_that_the_disassembler_writes_assembles_back(disassembly: Disassembly, name: str) -> None:
    disassembled = disassembly.of(name)
    assert any(found.read for found in disassembled), f"the disassembler reads no encoding of {name}"
    lines = _reassembled(disassembly.llvm, disassembled)
    assert not lines, _report(lines, sum(found.read for found in disassembled))


def test_the_disassembler_rejects_unassigned_opcode_values(disassembly: Disassembly) -> None:
    disassembled = disassembly.unassigned()
    assert disassembled
    lines = _misreads(disassembled)
    assert not lines, _report(lines, len(disassembled))
