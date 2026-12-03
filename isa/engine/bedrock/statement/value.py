"""The values that one place of a source line takes: register names, integers, floating-point values, a statement."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Self


class Values(ABC):
    """A set of values of one kind. Two places of the same kind combine; the shape of a line keeps kinds apart."""

    @abstractmethod
    def __and__(self, other: Self) -> Self: ...

    @abstractmethod
    def __sub__(self, other: Self) -> Self: ...

    @abstractmethod
    def __bool__(self) -> bool:
        """The set has a value."""

    @abstractmethod
    def sample(self) -> str:
        """The source text of one value of the set, which is not empty."""

    @abstractmethod
    def single(self) -> Self:
        """The set of the one value that sample() writes."""

    def __le__(self, other: Self) -> bool:
        return not self - other


@dataclass(frozen=True)
class Names(Values):
    """Register names, written as the line writes them."""

    names: frozenset[str]

    def __and__(self, other: Names) -> Names:
        return Names(self.names & other.names)

    def __sub__(self, other: Names) -> Names:
        return Names(self.names - other.names)

    def __bool__(self) -> bool:
        return bool(self.names)

    def sample(self) -> str:
        return min(self.names, key=_natural)

    def single(self) -> Names:
        return Names(frozenset({self.sample()}))


# The widths of a payload that can take a value the assembler does not know.
PAYLOAD_BITS = (8, 16, 32, 64, 128)


@dataclass(frozen=True, order=True)
class Unknown:
    """A value the assembler does not know, which a relocation writes into a payload of bits bits (the Assembler
    Contract chapter of the Bedrock ELF ABI specification). relative says that the relocation writes the distance to
    a target address; one relocation annotation does not give both kinds.
    """

    bits: int
    relative: bool = False


@dataclass(frozen=True)
class Integers(Values):
    """Values of an expression: inclusive intervals of known values, and the unknown values it takes."""

    intervals: tuple[tuple[int, int], ...]
    unknown: frozenset[Unknown] = frozenset()

    @classmethod
    def of(cls, intervals: Iterable[tuple[int, int]], unknown: Iterable[Unknown] = ()) -> Integers:
        """The union of the intervals, merged and in order."""
        merged: list[tuple[int, int]] = []
        for low, high in sorted(interval for interval in intervals if interval[0] <= interval[1]):
            if merged and low <= merged[-1][1] + 1:
                merged[-1] = (merged[-1][0], max(merged[-1][1], high))
            else:
                merged.append((low, high))
        return cls(tuple(merged), frozenset(unknown))

    @classmethod
    def point(cls, value: int) -> Integers:
        return cls(((value, value),))

    @classmethod
    def known(cls) -> Integers:
        """Every known value."""
        return _KNOWN

    @classmethod
    def every(cls) -> Integers:
        """Every value, known or not."""
        return _EVERY

    def __and__(self, other: Integers) -> Integers:
        found = [
            (max(low, other_low), min(high, other_high))
            for low, high in self.intervals
            for other_low, other_high in other.intervals
        ]
        return Integers.of(found, self.unknown & other.unknown)

    def __sub__(self, other: Integers) -> Integers:
        left = list(self.intervals)
        for cut_low, cut_high in other.intervals:
            left = [
                piece
                for low, high in left
                for piece in ((low, min(high, cut_low - 1)), (max(low, cut_high + 1), high))
                if piece[0] <= piece[1]
            ]
        return Integers.of(left, self.unknown - other.unknown)

    def __bool__(self) -> bool:
        return bool(self.intervals or self.unknown)

    def __contains__(self, value: int) -> bool:
        return any(low <= value <= high for low, high in self.intervals)

    def sample(self) -> str:
        if not self.intervals:
            found = min(self.unknown)
            return f"label@{'rel' if found.relative else 'abs'}{found.bits}"
        return str(self._nearest())

    def single(self) -> Integers:
        if not self.intervals:
            return Integers((), frozenset({min(self.unknown)}))
        return Integers.point(self._nearest())

    def _nearest(self) -> int:
        """The value nearest to 0."""
        return min((_nearest_zero(*interval) for interval in self.intervals), key=abs)


_KNOWN = Integers(((-(1 << 128), 1 << 128),))
_EVERY = Integers(
    _KNOWN.intervals, frozenset(Unknown(bits, relative) for bits in PAYLOAD_BITS for relative in (False, True))
)


@dataclass(frozen=True)
class FloatClass:
    """The values exactly representable in a floating-point format of bits bits and in no narrower one; example is
    the source text of one of them.
    """

    bits: int
    example: str


@dataclass(frozen=True)
class Floats(Values):
    """Floating-point values in the format of the operation size, by the narrowest format that holds each exactly."""

    classes: frozenset[FloatClass]

    def __and__(self, other: Floats) -> Floats:
        return Floats(self.classes & other.classes)

    def __sub__(self, other: Floats) -> Floats:
        return Floats(self.classes - other.classes)

    def __bool__(self) -> bool:
        return bool(self.classes)

    def sample(self) -> str:
        return self._narrowest().example

    def single(self) -> Floats:
        return Floats(frozenset({self._narrowest()}))

    def _narrowest(self) -> FloatClass:
        return min(self.classes, key=lambda found: found.bits)


@dataclass(frozen=True)
class Statements(Values):
    """An instruction statement with its parentheses, such as the body of REPcc. Every statement or none."""

    present: bool = True

    def __and__(self, other: Statements) -> Statements:
        return Statements(self.present and other.present)

    def __sub__(self, other: Statements) -> Statements:
        return Statements(self.present and not other.present)

    def __bool__(self) -> bool:
        return self.present

    def sample(self) -> str:
        return "(NOP)"

    def single(self) -> Statements:
        return self


def integer_name(prefix: str, bits: int, signed: bool) -> str:
    """How assembler syntax names an integer of bits bits: prefix, the width and s when it is signed (imm16s, disp8s,
    abs64).
    """
    return f"{prefix}{bits}{'s' if signed else ''}"


def field_integers(
    bits: int, signed: bool, width: int | None, values: frozenset[int] | None, unknown: bool
) -> Integers:
    """The expression values that a field or payload of bits bits takes (Instruction Statements section).

    values narrows the bit patterns the field holds; None is every pattern. The instruction sign-extends a signed field
    and zero-extends any other. Without a width the value is the extended field. At width w a value from -2^(w-1)
    through 2^w - 1 is taken when it is equal modulo 2^w to the extended field. unknown says that the place is a
    payload, which takes a value the assembler does not know as a value, not as a distance.
    """
    patterns = _intervals(values) if values is not None else [(0, (1 << bits) - 1)]
    half = 1 << (bits - 1)
    extended: list[tuple[int, int]] = []
    for low, high in patterns:
        if not signed or high < half:
            extended.append((low, high))
        elif low >= half:
            extended.append((low - (1 << bits), high - (1 << bits)))
        else:
            extended += [(low, half - 1), (-half, high - (1 << bits))]
    found = extended if width is None else [piece for low, high in extended for piece in _at_width(low, high, width)]
    return Integers.of(found, (Unknown(bits),) if unknown else ())


def _at_width(low: int, high: int, width: int) -> list[tuple[int, int]]:
    """The values from -2^(w-1) through 2^w - 1 that are equal modulo 2^w to a value from low through high."""
    modulus = 1 << width
    if high - low + 1 >= modulus:
        residues = [(0, modulus - 1)]
    elif low % modulus <= high % modulus:
        residues = [(low % modulus, high % modulus)]
    else:
        residues = [(low % modulus, modulus - 1), (0, high % modulus)]
    found = list(residues)
    for start, end in residues:
        if end >= modulus // 2:
            found.append((max(start, modulus // 2) - modulus, end - modulus))
    return found


def _intervals(values: frozenset[int]) -> list[tuple[int, int]]:
    found: list[tuple[int, int]] = []
    for value in sorted(values):
        if found and value == found[-1][1] + 1:
            found[-1] = (found[-1][0], value)
        else:
            found.append((value, value))
    return found


def _nearest_zero(low: int, high: int) -> int:
    return 0 if low <= 0 <= high else (low if low > 0 else high)


def _natural(name: str) -> tuple[str, int]:
    """R2 before R10."""
    stem = name.rstrip("0123456789")
    return stem, int(name[len(stem) :] or -1)
