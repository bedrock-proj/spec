"""IEEE 754 binary interchange formats: the widths of their fields."""

from __future__ import annotations

from enum import StrEnum


class FloatFormat(StrEnum):
    """An IEEE 754 binary interchange format: a sign bit, then the biased exponent, then the trailing significand
    (the fraction).
    """

    BINARY16 = "binary16"
    BINARY32 = "binary32"
    BINARY64 = "binary64"

    @property
    def exponent_bits(self) -> int:
        return _FIELDS[self][0]

    @property
    def fraction_bits(self) -> int:
        return _FIELDS[self][1]

    @property
    def bits(self) -> int:
        return 1 + self.exponent_bits + self.fraction_bits

    @property
    def bias(self) -> int:
        return (1 << (self.exponent_bits - 1)) - 1

    def encoding(self, sign: int, exponent: int, fraction: int) -> int:
        """The encoding with these field values."""
        return sign << (self.bits - 1) | exponent << self.fraction_bits | fraction

    @property
    def max_exponent(self) -> int:
        """The biased exponent of infinities and NaNs: all ones."""
        return (1 << self.exponent_bits) - 1

    @property
    def default_nan(self) -> int:
        """The default quiet NaN: sign 0, the exponent all ones, the most significant fraction bit 1 and the other
        fraction bits 0.
        """
        return self.encoding(0, self.max_exponent, 1 << (self.fraction_bits - 1))


_FIELDS = {FloatFormat.BINARY16: (5, 10), FloatFormat.BINARY32: (8, 23), FloatFormat.BINARY64: (11, 52)}
