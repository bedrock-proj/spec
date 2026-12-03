"""A line of assembler source read into tokens, and the encodings that take it (Instruction Statements section).

The line is one instruction statement: an optional length request, the mnemonic with its suffixes, and the operands.
A term of an expression that names a symbol gives a value the assembler does not know. A target address is the
distance from address, the address of the instruction.
"""

from __future__ import annotations

import re
import struct
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass
from itertools import product

from bedrock.statement.encodings import Body, Bound, Encoding, Symbol, Template
from bedrock.statement.line import Hole, Part, Token
from bedrock.statement.value import Floats, Integers, Names, Statements, Unknown

PREFIX = re.compile(r"\s*LEN\s+(?P<length>0[xX][0-9A-Fa-f]+|0[bB][01]+|[1-9][0-9]*|0)\s*,\s*", re.IGNORECASE)
MNEMONIC = re.compile(r"\s*(?P<mnemonic>[A-Za-z][A-Za-z0-9]*(?:\.[A-Za-z0-9]+)*(?:/[A-Za-z0-9_]+)?)(?=\s|$)")
INTEGER = re.compile(r"0[xX][0-9A-Fa-f]+|0[bB][01]+|[1-9][0-9]*|0")
FLOAT = re.compile(
    r"0[xX](?:[0-9A-Fa-f]*\.[0-9A-Fa-f]+|[0-9A-Fa-f]+\.?)[pP][+-]?[0-9]+"
    r"|(?:[0-9]*\.[0-9]+|[0-9]+\.)(?:[eE][+-]?[0-9]+)?|[0-9]+[eE][+-]?[0-9]+"
)
NAME = re.compile(r"[A-Za-z_.][A-Za-z0-9_.$]*(?:@[A-Za-z0-9_]+)?")
QUOTED = re.compile(r"`(?:[^`\\]|\\[`\\])*`(?:@[A-Za-z0-9_]+)?")
PUNCTUATION = ("++", "--", "[", "]", ",", ":", "*", "+", "-")
# The struct format of each binary interchange format, by its width.
FORMATS = {16: "e", 32: "f", 64: "d"}


@dataclass(frozen=True)
class Statement:
    """A line read into its length request, its mnemonic spelling and the tokens of its operands."""

    requested: int | None
    spelling: str
    tokens: tuple[str, ...]


def read(line: str) -> Statement:
    """The statement of the line. Raises ValueError when the line is not one."""
    text = _without_comment(line)
    prefix = PREFIX.match(text)
    requested = int(prefix["length"], 0) if prefix is not None else None
    rest = text[prefix.end() :] if prefix is not None else text
    found = MNEMONIC.match(rest)
    if found is None:
        raise ValueError(f"{line!r} is not an instruction statement")
    return Statement(requested, found["mnemonic"].upper(), tuple(_tokens(rest[found.end() :], line)))


def taking(
    found: Sequence[Template],
    statement: Statement,
    registers: frozenset[str],
    address: int,
    widths: Mapping[str, int] | None = None,
) -> list[Encoding]:
    """The encodings that take the statement, shortest first. With a length request, only extended forms whose
    length field gives the requested length and whose required length the request holds take it. registers are the
    register names, which no expression names. widths gives the payload width of each symbol; a payload of another
    width, or a symbol without one, does not take it. Without widths, a payload of every width takes a symbol. Raises
    ValueError when no length field gives the requested length.
    """
    requested = statement.requested
    if requested is not None and not any(requested in template.lengths for template in found):
        raise ValueError(f"LEN {requested}: no length field gives a length of {requested} bytes")
    positions = _positions(statement.tokens)
    encodings: list[Encoding] = []
    for template in found:
        if statement.spelling not in template.spellings or len(positions) != template.positions:
            continue
        if requested is not None and requested not in template.lengths:
            continue
        reading = _Reading(registers, address, template.size.bits if template.size is not None else None, widths)
        start, chosen = 0, []
        for group in template.groups:
            width = len(group[0].positions)
            tokens = [
                token
                for index, item in enumerate(positions[start : start + width])
                for token in ((",",) if index else ()) + item
            ]
            chosen.append(
                [(way, bound) for way in group if (bound := reading.matches(way.parts, tuple(tokens))) is not None]
            )
            start += width
        encodings += [
            Encoding(template, tuple(way for way, _ in picked), tuple(bound for _, bound in picked))
            for picked in product(*chosen)
        ]
    if requested is not None:
        encodings = [encoding for encoding in encodings if encoding.length <= requested]
    return sorted(encodings, key=lambda encoding: encoding.length)


def _without_comment(line: str) -> str:
    """The line up to a ; outside a quoted name."""
    quoted = False
    for index, char in enumerate(line):
        if char == "`":
            quoted = not quoted
        elif char == ";" and not quoted:
            return line[:index]
    return line


def _tokens(text: str, line: str) -> Iterator[str]:
    at = 0
    while at < len(text):
        if text[at].isspace():
            at += 1
            continue
        if text[at] == "(":
            depth, end = 0, at
            while end < len(text):
                depth += {"(": 1, ")": -1}.get(text[end], 0)
                end += 1
                if depth == 0:
                    break
            yield text[at:end]
            at = end
            continue
        if text[at] == "!":
            found = INTEGER.match(text, at + 1)
            if found is None:
                raise ValueError(f"{line!r}: ! takes an integer literal")
            yield text[at : found.end()]
            at = found.end()
            continue
        for pattern in (QUOTED, FLOAT, INTEGER, NAME):
            found = pattern.match(text, at)
            if found is not None:
                yield found.group()
                at = found.end()
                break
        else:
            punctuation = next((item for item in PUNCTUATION if text.startswith(item, at)), None)
            if punctuation is None:
                raise ValueError(f"{line!r}: unexpected {text[at]!r}")
            yield punctuation
            at += len(punctuation)


def _positions(tokens: Sequence[str]) -> list[tuple[str, ...]]:
    """The tokens of each operand: the tokens between the commas."""
    if not tokens:
        return []
    found: list[tuple[str, ...]] = [()]
    for token in tokens:
        if token == ",":
            found.append(())
        else:
            found[-1] += (token,)
    return found


@dataclass(frozen=True)
class _Reading:
    """What reading a token needs: the register names, the instruction address, the operation size in bits and the
    payload width of each symbol (None: every width).
    """

    registers: frozenset[str]
    address: int
    size: int | None
    widths: Mapping[str, int] | None

    def matches(self, parts: Sequence[Part], tokens: tuple[str, ...]) -> tuple[Bound, ...] | None:
        """The value that the tokens give each place of the parts, in order; None when they do not write the parts."""
        if not parts:
            return None if tokens else ()
        part, rest = parts[0], parts[1:]
        if isinstance(part, Token):
            return self.matches(rest, tokens[1:]) if tokens and tokens[0] == part.text else None
        values = part.values
        if isinstance(values, Integers):
            for end in range(1, 2 if part.literal else len(tokens) + 1):
                value = self._expression(part, tokens[:end])
                found = self.matches(rest, tokens[end:]) if value is not None else None
                if value is not None and found is not None:
                    return (value, *found)
            return None
        if not tokens:
            return None
        taken: Bound | None = None
        if isinstance(values, Names):
            if tokens[0].upper() in values.names and not tokens[0].startswith("`"):
                taken = tokens[0].upper()
        elif isinstance(values, Floats):
            taken = self._float(values, tokens[0])
        elif isinstance(values, Statements) and tokens[0].startswith("("):
            taken = Body(tokens[0].removeprefix("(").removesuffix(")").strip())
        found = self.matches(rest, tokens[1:]) if taken is not None else None
        return None if taken is None or found is None else (taken, *found)

    def _expression(self, hole: Hole, tokens: tuple[str, ...]) -> int | Symbol | None:
        """The value of an optional sign and terms with + or - between them, when the hole takes it; a term that
        names a symbol makes the value one the assembler does not know.
        """
        assert isinstance(hole.values, Integers)
        items = list(tokens)
        sign = items.pop(0) if items and items[0] in ("+", "-") else "+"
        value, terms = 0, []
        while items:
            term = items.pop(0)
            if INTEGER.fullmatch(term):
                value += int(term, 0) * (-1 if sign == "-" else 1)
            elif (NAME.fullmatch(term) and term.split("@")[0].upper() not in self.registers) or QUOTED.fullmatch(term):
                terms.append(term)
            else:
                return None
            if items:
                sign = items.pop(0)
                if sign not in ("+", "-") or not items:
                    return None
        relative = hole.distance is not None
        if terms:
            if self.widths is None:
                taken = any(found.relative == relative for found in hole.values.unknown)
            else:
                widths = self.widths
                taken = all(term in widths and Unknown(widths[term], relative) in hole.values.unknown for term in terms)
            return Symbol(" ".join(tokens), tuple(terms)) if taken else None
        if relative:
            assert hole.distance is not None
            return value if value in hole.values and value - self.address in hole.distance else None
        return value if value in hole.values else None

    def _float(self, values: Floats, token: str) -> float | None:
        """A floating-point value in the format of the operation size, when a payload of the hole holds it exactly."""
        if self.size not in FORMATS:
            return None
        code = FORMATS[self.size]
        if token.startswith("!"):
            pattern = int(token[1:], 0)
            if pattern >= 1 << self.size:
                return None
            (value,) = struct.unpack(f"<{code}", pattern.to_bytes(self.size // 8, "little"))
        elif FLOAT.fullmatch(token.lstrip("+-")):
            text = token.lstrip("+-")
            number = float.fromhex(text) if text[:2] in ("0x", "0X") else float(text)
            (value,) = struct.unpack(f"<{code}", struct.pack(f"<{code}", -number if token.startswith("-") else number))
        else:
            return None
        narrowest = next(
            bits for bits, format_ in sorted(FORMATS.items()) if bits <= self.size and _exact(value, format_)
        )
        return value if any(found.bits == narrowest for found in values.classes) else None


def _exact(value: float, format_: str) -> bool:
    """value has the same encoding after a round trip through the format, or is not a number."""
    try:
        (back,) = struct.unpack(f"<{format_}", struct.pack(f"<{format_}", value))
    except OverflowError:
        return False
    return back == value or (back != back and value != value)
