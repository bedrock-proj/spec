"""Bit strings: fixed bits, field letters and reserved bits. The modules of this package give the letters
named fields and layouts, and use a pattern as a collection key.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Annotated

from pydantic import PlainValidator

# The bits of a byte.
BYTE = 8
# 0 and 1 are fixed bits, a letter is a field, _ is a reserved bit.
_BITS = re.compile(r"[01_a-zA-Z]+")


@dataclass(frozen=True)
class FieldRun:
    """Contiguous bits taken by one letter of a bit string. Bit 0 is the rightmost bit."""

    letter: str
    msb: int
    lsb: int

    @property
    def width(self) -> int:
        return self.msb - self.lsb + 1

    @property
    def mask(self) -> int:
        return ((1 << self.width) - 1) << self.lsb


@dataclass(frozen=True)
class BitPattern:
    text: str
    width: int
    fixed_mask: int
    fixed_value: int
    reserved_mask: int
    runs: tuple[FieldRun, ...]

    @classmethod
    def parse(cls, text: str) -> BitPattern:
        if not _BITS.fullmatch(text):
            raise ValueError(f"bit string {text!r} may use only 0, 1, _ and letters")
        bits = list(text)
        width = len(bits)
        fixed_mask = fixed_value = reserved_mask = 0
        runs: list[FieldRun] = []
        for index, bit in enumerate(bits):
            position = width - 1 - index
            if bit in "01":
                fixed_mask |= 1 << position
                fixed_value |= int(bit) << position
            elif bit == "_":
                reserved_mask |= 1 << position
            elif runs and runs[-1].letter == bit and runs[-1].lsb == position + 1:
                runs[-1] = FieldRun(bit, runs[-1].msb, position)
            elif any(run.letter == bit for run in runs):
                raise ValueError(f"bit string {text!r}: letter {bit!r} is not contiguous")
            else:
                runs.append(FieldRun(bit, position, position))
        return cls(text, width, fixed_mask, fixed_value, reserved_mask, tuple(runs))

    @property
    def letters(self) -> frozenset[str]:
        return frozenset(run.letter for run in self.runs)

    def run(self, letter: str) -> FieldRun:
        for run in self.runs:
            if run.letter == letter:
                return run
        raise KeyError(letter)

    def run_at(self, msb: int, lsb: int) -> FieldRun | None:
        for run in self.runs:
            if run.msb == msb and run.lsb == lsb:
                return run
        return None

    def with_value(self, letter: str, value: int) -> BitPattern:
        """This pattern with the bits of a letter fixed to value."""
        run = self.run(letter)
        if not 0 <= value < 1 << run.width:
            raise ValueError(f"{value} does not fit field {letter} of {self.text}")
        start = self.width - 1 - run.msb
        return BitPattern.parse(self.text[:start] + format(value, f"0{run.width}b") + self.text[start + run.width :])

    def values_in(self, msb: int, lsb: int) -> frozenset[int]:
        """Every value of bits msb..lsb that the fixed bits allow."""
        width = msb - lsb + 1
        window = ((1 << width) - 1) << lsb
        fixed = self.fixed_mask & window
        free = [bit for bit in range(lsb, msb + 1) if not fixed >> bit & 1]
        values = set()
        for combination in range(1 << len(free)):
            value = self.fixed_value & fixed
            for index, bit in enumerate(free):
                if combination >> index & 1:
                    value |= 1 << bit
            values.add(value >> lsb)
        return frozenset(values)


def _validate(value: object) -> BitPattern:
    if isinstance(value, BitPattern):
        return value
    if not isinstance(value, str):
        raise ValueError("not a bit string")
    return BitPattern.parse(value)


BitPatternField = Annotated[BitPattern, PlainValidator(_validate)]
