"""IEEE 754 binary interchange formats: the widths of their fields and the parameters of their values."""

from __future__ import annotations

from enum import StrEnum


class FloatFormat(StrEnum):
    """An IEEE 754 binary interchange format: the sign S, then the biased exponent E (w bits), then the trailing
    significand field T (t bits). The names of the properties follow IEEE 754-2019 3.3 and 3.4.
    """

    BINARY16 = "binary16"
    BINARY32 = "binary32"
    BINARY64 = "binary64"

    @property
    def exponent_bits(self) -> int:
        """w."""
        return _FIELDS[self][0]

    @property
    def trailing_significand_bits(self) -> int:
        """t."""
        return _FIELDS[self][1]

    @property
    def bits(self) -> int:
        return 1 + self.exponent_bits + self.trailing_significand_bits

    @property
    def bias(self) -> int:
        return (1 << (self.exponent_bits - 1)) - 1

    def encoding(self, sign: int, exponent: int, trailing: int) -> int:
        """The encoding with these values of S, E and T."""
        return sign << (self.bits - 1) | exponent << self.trailing_significand_bits | trailing

    @property
    def special_exponent(self) -> int:
        """The biased exponent of infinities and NaNs: all ones."""
        return (1 << self.exponent_bits) - 1

    @property
    def default_nan(self) -> int:
        """The default quiet NaN: S = 0, E all ones, the most significant bit of T 1 and the other bits of T 0."""
        return self.encoding(0, self.special_exponent, 1 << (self.trailing_significand_bits - 1))


_FIELDS = {FloatFormat.BINARY16: (5, 10), FloatFormat.BINARY32: (8, 23), FloatFormat.BINARY64: (11, 52)}
