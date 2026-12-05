"""FP's part of the assembler: how a line writes an EA operand in a floating-point immediate form, and the encoding
that a floating-point value gives the payload (Expressions and Literals section, U-271, U-284).
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass
from fractions import Fraction

from bedrock.assembler.expression import TokenValues, Values
from bedrock.assembler.extension import EaEncoding, EaFormSpelling, EaWriting, Hole, SpellContext, Spelled, ToEa
from bedrock.declaration.error import LoadError
from bedrock.fp.ea.form.compact.immediate import FloatImmediateForm
from bedrock.fp.size import FloatFormat
from bedrock.instruction.encoding import EaChoice

# `!`, the size suffix name of a format or nothing, and an integer literal.
_MARKED = re.compile(r"!(?P<name>[A-Za-z]*)(?P<literal>.+)")
# A hexadecimal floating constant of the C language without its sign.
_HEXADECIMAL = re.compile(
    r"0[xX](?P<digits>[0-9A-Fa-f]*)(?:\.(?P<fraction>[0-9A-Fa-f]*))?[pP](?P<exponent>[+-]?[0-9]+)"
)

# The sign of a value and its magnitude, None for an infinity.
type _Datum = tuple[int, Fraction | None]


class FloatImmediateSpelling(EaFormSpelling[FloatImmediateForm]):
    """A floating-point value in the format of the operand's width. A payload takes the values that it and the
    operand's format both hold exactly; a payload of another format than the operand's also takes its own encodings
    written after `!` and the payload's size suffix name.
    """

    form_type = FloatImmediateForm

    def spelled(self, form: FloatImmediateForm, writing: EaWriting, host: SpellContext) -> Sequence[Spelled]:
        operand = next((format_ for format_ in FloatFormat if format_.bits == writing.width), None)
        if operand is None:
            raise LoadError(f"{writing.owner} has no floating-point format for an immediate of {form.path}")
        found: list[Spelled] = []
        for encoding in form.encodings(host.address_bits):
            payload = encoding.payload
            assert payload is not None, f"{form.path}: every variant has a size"
            values = Floats(
                classes=frozenset(
                    format_ for format_ in FloatFormat if format_.bits <= min(payload.bits, operand.bits)
                ),
                named=frozenset() if payload.format is operand else frozenset({payload.size.identity.upper()}),
                operand=operand,
                payload=payload.format,
            )
            hole = Hole(values, (writing.owner,), into=ToEa(writing.owner))
            found.append(Spelled((hole,), EaEncoding(writing.owner, EaChoice(form, encoding))))
        return found


@dataclass(frozen=True)
class Floats(TokenValues):
    """The values that a floating-point immediate payload of format `payload` takes in an operand of format
    `operand`. `classes` are values in the operand's format, each class the values that the class's format is the
    narrowest format to hold exactly. `named` are the size suffix names that a line writes after `!` to give the
    payload's own encoding.
    """

    classes: frozenset[FloatFormat]
    named: frozenset[str]
    operand: FloatFormat
    payload: FloatFormat

    def __and__(self, other: Values) -> Floats:
        if not isinstance(other, Floats):
            raise TypeError(f"cannot intersect Floats with {type(other).__name__}")
        return Floats(self.classes & other.classes, self.named & other.named, self.operand, self.payload)

    def __sub__(self, other: Values) -> Floats:
        if not isinstance(other, Floats):
            raise TypeError(f"cannot subtract {type(other).__name__} from Floats")
        return Floats(self.classes - other.classes, self.named - other.named, self.operand, self.payload)

    def __bool__(self) -> bool:
        return bool(self.classes or self.named)

    def sample(self) -> str:
        if self.classes:
            return _example(min(self.classes, key=lambda found: found.bits))
        return f"!{min(self.named)}0"

    def single(self) -> Floats:
        if self.classes:
            narrowest = min(self.classes, key=lambda found: found.bits)
            return Floats(frozenset({narrowest}), frozenset(), self.operand, self.payload)
        return Floats(frozenset(), frozenset({min(self.named)}), self.operand, self.payload)

    def read(self, token: str) -> int | None:
        """The payload's encoding of the value that `token` writes, when the payload takes it.

        A floating constant is rounded to the operand's format, and `!` and an integer literal is an encoding in that
        format. The payload takes the value when the narrowest format that holds it exactly is one of the classes. A
        NaN converts exactly only to its own format. `!`, a size suffix name in `named` and an integer literal is the
        payload's own encoding.
        """
        marked = _MARKED.fullmatch(token)
        if marked is None:
            encoding = _encoded(self.operand, _number(token))
        else:
            encoding = int(marked["literal"], 0)
            if marked["name"]:
                taken = marked["name"].upper() in self.named and encoding < 1 << self.payload.bits
                return encoding if taken else None
            if encoding >= 1 << self.operand.bits:
                return None
        datum = _decoded(self.operand, encoding)
        if datum is None:
            return encoding if self.payload is self.operand else None
        narrowest = next(format_ for format_ in FloatFormat if _decoded(format_, _encoded(format_, datum)) == datum)
        return _encoded(self.payload, datum) if narrowest in self.classes else None


def _example(format_: FloatFormat) -> str:
    """The source text of 1 + 2^-t (t the trailing significand bits of `format_`), which `format_` is the narrowest
    format to hold exactly.
    """
    return float.hex(1 + 2.0**-format_.trailing_significand_bits)


def _number(text: str) -> _Datum:
    """The value of a decimal or hexadecimal floating constant of the C language with an optional sign."""
    sign = 1 if text.startswith("-") else 0
    body = text.lstrip("+-")
    hexadecimal = _HEXADECIMAL.fullmatch(body)
    if hexadecimal is None:
        return sign, Fraction(body)
    fraction = hexadecimal["fraction"] or ""
    scale = int(hexadecimal["exponent"]) - 4 * len(fraction)
    return sign, int(hexadecimal["digits"] + fraction, 16) * Fraction(2) ** scale


def _encoded(format_: FloatFormat, datum: _Datum) -> int:
    """The encoding in `format_` of `datum` rounded to nearest, ties to even; an infinity when it overflows."""
    sign, magnitude = datum
    t = format_.trailing_significand_bits
    if magnitude is None:
        return format_.encoding(sign, format_.special_exponent, 0)
    if magnitude == 0:
        return format_.encoding(sign, 0, 0)
    exponent = magnitude.numerator.bit_length() - magnitude.denominator.bit_length()
    if Fraction(2) ** exponent > magnitude:
        exponent -= 1
    exponent = max(exponent, 1 - format_.bias)
    significand = round(magnitude / Fraction(2) ** (exponent - t))
    if significand == 1 << (t + 1):
        exponent, significand = exponent + 1, significand >> 1
    if exponent > format_.bias:
        return format_.encoding(sign, format_.special_exponent, 0)
    if significand < 1 << t:
        return format_.encoding(sign, 0, significand)
    return format_.encoding(sign, exponent + format_.bias, significand - (1 << t))


def _decoded(format_: FloatFormat, encoding: int) -> _Datum | None:
    """The value that `encoding` gives in `format_`, or None for a NaN."""
    t = format_.trailing_significand_bits
    sign = encoding >> (format_.bits - 1)
    biased = encoding >> t & format_.special_exponent
    trailing = encoding & ((1 << t) - 1)
    if biased == format_.special_exponent:
        return None if trailing else (sign, None)
    if biased == 0:
        return sign, trailing * Fraction(2) ** (1 - format_.bias - t)
    return sign, ((1 << t) | trailing) * Fraction(2) ** (biased - format_.bias - t)
