"""The encoding of one instruction statement of assembler source, from the instruction and EA declarations.

A statement is an optional length request (LEN n,), a mnemonic with its size suffix and operands in the syntax order
of a form. An operand is a register name, an EA operand in the notation of a compact EA form ([PC + disp64], [R0],
imm32s), a fixed register, or a payload operand of the form in its notation (imm32s for a 32-bit relative target). A
payload the notation names (disp64, imm32s) is encoded as zero: the statement gives where a relocation writes it. Of
the forms that encode the statement, the encoding of the shortest required length is the result (U-279).
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from dataclasses import dataclass

from bedrock.bits import BitPattern
from bedrock.ea.form.compact import CompactForm
from bedrock.instruction import Instruction
from bedrock.instruction.form import Form, FormVariant
from bedrock.instruction.operand import Operand
from bedrock.instruction.operand.ea import EaOperand
from bedrock.instruction.operand.fixed_register import FixedRegisterOperand
from bedrock.instruction.operand.fixed_size import FixedSizeOperand
from bedrock.instruction.operand.group import GroupOperand
from bedrock.instruction.operand.size import SizeOperand
from bedrock.loader.registry import Registry
from bedrock.opcode_space.table import OpcodeSpaceTable

STATEMENT = re.compile(
    r"(?:LEN\s+(?P<length>\d+)\s*,\s*)?(?P<mnemonic>[A-Za-z][A-Za-z0-9]*)(?:\.(?P<size>[A-Z]))?\s*(?P<operands>.*)"
)
BYTE = 8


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


@dataclass(frozen=True)
class _Match:
    """A form variant with every field letter set, the EA payloads its operands select, and its required length."""

    space_bits: BitPattern
    encoding: BitPattern
    payloads: tuple[tuple[str, int], ...]
    required: int


def assemble(registry: Registry, statement: str) -> Encoded:
    """The encoding of statement. Raises ValueError when no form encodes it. Needs resolved references."""
    parsed = STATEMENT.fullmatch(statement.strip())
    if parsed is None:
        raise ValueError(f"{statement!r} is not an instruction statement")
    mnemonic, size = parsed["mnemonic"], parsed["size"]
    operands = _split(parsed["operands"])
    instruction = next(
        (entity for entity in registry if isinstance(entity, Instruction) and entity.name == mnemonic), None
    )
    if instruction is None:
        raise ValueError(f"{statement!r}: no instruction {mnemonic}")
    table = next(entity for entity in registry if isinstance(entity, OpcodeSpaceTable))
    requested = int(parsed["length"]) if parsed["length"] is not None else None
    found = [
        match
        for form in instruction.forms
        for variant in form.variants
        for match in _matches(registry, form, variant, size, operands)
        if requested is None or (table.length.field in match.space_bits.letters and match.required <= requested)
    ]
    if not found:
        raise ValueError(f"{statement!r}: no form of {mnemonic} encodes it")
    match = min(found, key=lambda match: match.required)
    length = requested if requested is not None else match.required
    space_bits = match.space_bits
    if table.length.field in space_bits.letters:
        space_bits = space_bits.with_value(table.length.field, length - table.length.base)
    bits = space_bits.text + match.encoding.text
    data = int(bits, 2).to_bytes(len(bits) // BYTE, "big")
    payloads = []
    for name, width in match.payloads:
        payloads.append(PayloadField(name, len(data), width))
        data += bytes(width // BYTE)
    return Encoded(data + bytes(length - len(data)), tuple(payloads))


def _split(text: str) -> list[str]:
    """The operands, split at the commas outside brackets."""
    operands, depth, current = [], 0, ""
    for char in text:
        depth += {"[": 1, "]": -1}.get(char, 0)
        if char == "," and depth == 0:
            operands.append(current.strip())
            current = ""
        else:
            current += char
    if current.strip():
        operands.append(current.strip())
    return operands


def _matches(
    registry: Registry, form: Form, variant: FormVariant, size: str | None, operands: list[str]
) -> Iterator[_Match]:
    """Each way the variant encodes the size suffix and the operands."""
    encoding = variant.encoding
    if not _size(form, size):
        return
    sizes = [(letter, operand) for letter, operand in form.fields.labelled() if isinstance(operand, SizeOperand)]
    for letter, operand in sizes:
        encoding = encoding.with_value(letter, operand.table.get().values[size or ""])
    if len(operands) != len(form.syntax_order):
        return
    choices: list[list[tuple[BitPattern, list[tuple[str, int]]]]] = [[(encoding, [])]]
    named: dict[str, str] = {}
    for name, text in zip(form.syntax_order, operands, strict=True):
        letter, operand = _operand(form, name.name)
        if name.name in variant.bits:
            if text != operand.notation(variant.bits[name.name]):
                return
            named[name.name] = text
            continue
        choices.append(
            [
                (pattern, [*payloads, *more])
                for pattern, payloads in choices[-1]
                for pattern, more in _operand_encodings(registry, operand, letter, pattern, text)
            ]
        )
    if any(operand.name not in named for operand in form.payload):
        return
    # The payloads of the form follow the EA payloads, in the order the form declares them (Payload Order).
    trailing = [(named[operand.name], variant.bits[operand.name]) for operand in form.payload]
    space = form.opcode_space.get()
    for pattern, payloads in choices[-1]:
        payloads = [*payloads, *trailing]
        if pattern.runs:
            continue
        required = space.bytes + sum(bits for _, bits in payloads) // BYTE
        yield _Match(space.framing, pattern, tuple(payloads), required)


def _size(form: Form, size: str | None) -> bool:
    """The suffix is a size that the form's size operand allows, or the form's fixed size, or absent without one."""
    for operand in form.fields:
        if isinstance(operand, SizeOperand):
            return size is not None and size in operand.allowed_names(form.origin)
    for operand in form.fixed:
        if isinstance(operand, FixedSizeOperand):
            return size == operand.size.get().name
    return size is None


def _operand(form: Form, name: str) -> tuple[str | None, Operand]:
    """The operand of a name and its field letter; a payload or fixed operand has no letter."""
    for letter, operand in form.fields.labelled():
        if operand.name == name:
            return letter, operand
    found = form.operand(name)
    assert found is not None, f"{form.origin}: syntax_order names {name}"
    return None, found


def _operand_encodings(
    registry: Registry, operand: Operand, letter: str | None, pattern: BitPattern, text: str
) -> Iterator[tuple[BitPattern, list[tuple[str, int]]]]:
    """The pattern with the operand's field set for text, and the payloads that it selects. None if text does not
    fit the operand, or if the operand is of a kind that this encoder does not encode.
    """
    if isinstance(operand, FixedRegisterOperand):
        if text == operand.target.get().name:
            yield pattern, []
    elif isinstance(operand, GroupOperand) and letter is not None:
        register = next((member for member in operand.group.get().members if member.name == text), None)
        if register is not None and register.encoding is not None:
            yield pattern.with_value(letter, register.encoding // operand.per_value), []
    elif isinstance(operand, EaOperand) and letter is not None:
        excluded = {form.get().path for form in operand.exclude}
        for form in operand.profile.get().all_forms:
            if isinstance(form, CompactForm) and form.path not in excluded:
                for value, payloads in _compact(form, text):
                    yield pattern.with_value(letter, value), payloads


def _compact(form: CompactForm, text: str) -> Iterator[tuple[int, list[tuple[str, int]]]]:
    """Each compact value of the form whose notation the text spells, with its payload."""
    registers = {
        f"{field.group.get().notation}({letter})": (letter, field) for letter, field in form.register_fields().items()
    }
    for encoding in form.encodings():
        payload = form.payload_name(encoding.payload) if encoding.payload is not None else None
        notation = form.notation(encoding.variant, payload)
        if notation is None:
            continue
        expression = re.escape(notation)
        for placeholder, (letter, _) in registers.items():
            expression = expression.replace(re.escape(placeholder), f"(?P<{letter}>[A-Za-z0-9]+)")
        found = re.fullmatch(expression, text)
        if found is None:
            continue
        pattern = encoding.pattern
        for letter, field in registers.values():
            register = next((member for member in field.group.get().members if member.name == found[letter]), None)
            if register is None or register.encoding is None:
                break
            pattern = pattern.with_value(letter, register.encoding // field.per_value)
        else:
            bits = encoding.payload.bits if encoding.payload is not None else None
            yield int(pattern.text, 2), ([(payload, bits)] if payload is not None and bits is not None else [])
