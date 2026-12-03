"""FP's part of the assembler: how a line writes an EA operand in a floating-point immediate form, and the encoding
that a floating-point value gives its payload (Expressions and Literals section, U-271, U-284).
"""

from __future__ import annotations

import re
import struct
from dataclasses import dataclass

from bedrock.errors import LoadError
from bedrock.fp.ea.float_immediate import FloatImmediateForm
from bedrock.fp.ea.float_payload import FloatPayload
from bedrock.fp.float_format import FloatFormat
from bedrock.instruction.record import EaChoice
from bedrock.statement.ea import spelled
from bedrock.statement.line import Hole, ToEa
from bedrock.statement.parse import FLOAT, INTEGER
from bedrock.statement.spelled import EaEncoding, EaWriting, Spelled
from bedrock.statement.value import TokenValues

# The struct format character of each interchange format, which packs and unpacks a Python float in it.
STRUCT = {FloatFormat.BINARY16: "e", FloatFormat.BINARY32: "f", FloatFormat.BINARY64: "d"}
# ! with the size suffix name of a format, then an integer literal.
NAMED = re.compile(r"!(?P<name>[A-Za-z]*)(?P<literal>.+)")


@spelled.register
def _float_immediate(form: FloatImmediateForm, writing: EaWriting) -> list[Spelled]:
    """A floating-point value in the format of the operand's width. A payload of a narrower format takes the values
    that it holds exactly and no narrower format does; a payload of another format also takes its own encodings
    written after ! and the payload's size suffix name.
    """
    operand = next((found for found in FloatFormat if found.bits == writing.width), None)
    if operand is None:
        raise LoadError(f"{writing.owner} has no floating-point format for an immediate of {form.path}")
    found: list[Spelled] = []
    owner = writing.owner
    for encoding in form.encodings():
        payload = encoding.payload
        assert payload is not None
        classes = frozenset(
            _class(format_) for format_ in FloatFormat if format_.bits <= min(payload.bits, operand.bits)
        )
        named = frozenset() if payload.format is operand else frozenset({payload.size.name})
        values = Floats(classes, named, operand, payload)
        choice = EaChoice(form.name, encoding.pattern, payload=payload.bits, payload_name=form.payload_name(payload))
        found.append(Spelled((Hole(values, (owner,), into=ToEa(owner)),), EaEncoding(owner, choice)))
    return found


@dataclass(frozen=True)
class FloatClass:
    """The values exactly representable in a floating-point format of bits bits and in no narrower one; example is
    the source text of one of them.
    """

    bits: int
    example: str


@dataclass(frozen=True)
class Floats(TokenValues):
    """The values that a floating-point immediate payload takes. classes are the values in the operand's format, by
    the narrowest format that holds each exactly; named are the size suffix names that a line writes after ! to give
    the payload's own encoding. operand is the operand's format and payload the payload, which reading needs.
    """

    classes: frozenset[FloatClass]
    named: frozenset[str] = frozenset()
    operand: FloatFormat | None = None
    payload: FloatPayload | None = None

    def __and__(self, other: Floats) -> Floats:
        return Floats(self.classes & other.classes, self.named & other.named, self.operand, self.payload)

    def __sub__(self, other: Floats) -> Floats:
        return Floats(self.classes - other.classes, self.named - other.named, self.operand, self.payload)

    def __bool__(self) -> bool:
        return bool(self.classes or self.named)

    def sample(self) -> str:
        if self.classes:
            return min(self.classes, key=lambda found: found.bits).example
        return f"!{min(self.named)}0"

    def single(self) -> Floats:
        if self.classes:
            return Floats(frozenset({min(self.classes, key=lambda found: found.bits)}), frozenset(), *self._reading())
        return Floats(frozenset(), frozenset({min(self.named)}), *self._reading())

    def read(self, token: str) -> int | None:
        """The payload's encoding of the value that the token writes, when the payload takes it.

        A floating constant is rounded to the operand's format; ! and an integer literal is an encoding in that
        format. The payload takes either value when the narrowest format that holds it exactly is one of its classes,
        and holds it in the payload's format. A NaN converts exactly only to its own format. ! with the payload's size
        suffix name and an integer literal is the payload's own encoding.
        """
        operand, payload = self._reading()
        if operand is None or payload is None:
            return None
        named = NAMED.fullmatch(token)
        if named is not None and named["name"]:
            literal = named["literal"]
            if named["name"].upper() not in self.named or not INTEGER.fullmatch(literal):
                return None
            encoding = int(literal, 0)
            return encoding if encoding < 1 << payload.bits else None
        if named is not None:
            if not INTEGER.fullmatch(named["literal"]):
                return None
            encoding = int(named["literal"], 0)
            if encoding >= 1 << operand.bits:
                return None
            value = _value(operand, encoding)
        elif FLOAT.fullmatch(token.lstrip("+-")):
            text = token.lstrip("+-")
            number = float.fromhex(text) if text[:2] in ("0x", "0X") else float(text)
            value = _value(operand, _encoding(operand, -number if token.startswith("-") else number))
            encoding = _encoding(operand, value)
        else:
            return None
        narrowest = next(format_ for format_ in FloatFormat if _exact(value, format_, operand))
        if not any(found.bits == narrowest.bits for found in self.classes):
            return None
        return encoding if payload.format is operand else _encoding(payload.format, value)

    def _reading(self) -> tuple[FloatFormat | None, FloatPayload | None]:
        return self.operand, self.payload


def _class(format_: FloatFormat) -> FloatClass:
    """The values that format_ holds exactly and no narrower format does; 1 + 2^-t (t the trailing significand bits)
    is one of them.
    """
    return FloatClass(format_.bits, float.hex(1 + 2.0**-format_.trailing_significand_bits))


def _encoding(format_: FloatFormat, value: float) -> int:
    """The encoding of value in format_, rounded to nearest, ties to even."""
    return int.from_bytes(struct.pack(f"<{STRUCT[format_]}", value), "little")


def _value(format_: FloatFormat, encoding: int) -> float:
    (value,) = struct.unpack(f"<{STRUCT[format_]}", encoding.to_bytes(format_.bits // 8, "little"))
    return value


def _exact(value: float, format_: FloatFormat, operand: FloatFormat) -> bool:
    """format_ is no wider than the operand's format and holds value exactly. A NaN converts exactly only to its own
    format.
    """
    if format_.bits > operand.bits:
        return False
    if value != value:
        return format_ is operand
    try:
        return _value(format_, _encoding(format_, value)) == value
    except OverflowError:
        return False
