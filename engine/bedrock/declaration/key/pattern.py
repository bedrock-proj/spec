"""MSB-first bit-pattern key (`0`, `1`, `_`, `[A-Za-z]`)."""

from __future__ import annotations

import re
from dataclasses import dataclass

from bedrock.declaration.error import LoadError
from bedrock.declaration.key import Key
from bedrock.declaration.key.bit_range import BitRange

_PATTERN_RE = re.compile(r"^[01_A-Za-z]+$")


@dataclass(frozen=True)
class Pattern(Key[str]):
    """Bit pattern string ordered MSB-first (index 0 is bit `width - 1`)."""

    bits: str

    def __post_init__(self) -> None:
        if not self.bits or _PATTERN_RE.fullmatch(self.bits) is None:
            raise ValueError(f"invalid bit pattern {self.bits!r}")

    @property
    def width(self) -> int:
        return len(self.bits)

    @property
    def letters(self) -> frozenset[str]:
        return frozenset(ch for ch in self.bits if ch.isalpha())

    def runs(self, letter: str) -> tuple[BitRange, ...]:
        """Return contiguous BitRange runs occupied by `letter`, ordered from MSB to LSB."""
        if len(letter) != 1 or not letter.isalpha():
            raise LoadError(f"invalid pattern field letter {letter!r}")
        width = len(self.bits)
        found: list[BitRange] = []
        run_msb: int | None = None
        run_lsb: int | None = None
        for index, ch in enumerate(self.bits):
            bit = width - 1 - index
            if ch == letter:
                if run_msb is None:
                    run_msb = bit
                run_lsb = bit
            elif run_msb is not None and run_lsb is not None:
                found.append(BitRange(msb=run_msb, lsb=run_lsb))
                run_msb = None
                run_lsb = None
        if run_msb is not None and run_lsb is not None:
            found.append(BitRange(msb=run_msb, lsb=run_lsb))
        return tuple(found)

    def single_run(self, letter: str) -> BitRange:
        """Return the single contiguous BitRange for `letter`, or raise LoadError."""
        found = self.runs(letter)
        if len(found) != 1:
            raise LoadError(f"pattern {self.bits!r} must contain one contiguous run of {letter!r}, found {len(found)}")
        return found[0]

    def fixed_mask_and_value(self) -> tuple[int, int]:
        """Return `(mask, value)` integers for the fixed `'0'` and `'1'` bits."""
        mask = 0
        value = 0
        width = len(self.bits)
        for index, ch in enumerate(self.bits):
            bit = 1 << (width - 1 - index)
            if ch == "1":
                mask |= bit
                value |= bit
            elif ch == "0":
                mask |= bit
        return mask, value

    def with_value(self, letter: str, value: int) -> Pattern:
        """Replace the single contiguous run of `letter` with MSB-first binary digits of `value`."""
        run = self.single_run(letter)
        if value < 0 or value >= (1 << run.width):
            raise ValueError(f"value {value} does not fit {run.width}-bit field {letter!r}")
        digits = format(value, f"0{run.width}b")
        return Pattern(self.bits.replace(letter * run.width, digits, 1))

    def values_in(self, bit_range: BitRange) -> frozenset[int]:
        """Return all integer values matched inside `bit_range`."""
        bit_range.check_within(self.width)
        start = self.width - 1 - bit_range.msb
        end = self.width - bit_range.lsb
        values = [0]
        for ch in self.bits[start:end]:
            if ch == "0":
                values = [v << 1 for v in values]
            elif ch == "1":
                values = [(v << 1) | 1 for v in values]
            else:
                values = [bit for v in values for bit in (v << 1, (v << 1) | 1)]
        return frozenset(values)

    def overlaps(self, other: Pattern) -> bool:
        if len(self.bits) != len(other.bits):
            return False
        for left, right in zip(self.bits, other.bits, strict=True):
            if {left, right} == {"0", "1"}:
                return False
        return True

    def describe(self) -> str:
        return repr(self.bits)
