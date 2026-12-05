"""IEEE 754 binary interchange formats and FP `Size` Mixin (D5)."""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel

from bedrock.declaration.error import LoadError
from bedrock.declaration.specification import Spec
from bedrock.size import Size


class FloatFormat(StrEnum):
    """IEEE 754 binary interchange format parameters (IEEE 754-2019 3.3 and 3.4)."""

    BINARY16 = "binary16"
    BINARY32 = "binary32"
    BINARY64 = "binary64"

    @property
    def exponent_bits(self) -> int:
        """Biased exponent field width `w`."""
        return _FORMAT_FIELDS[self][0]

    @property
    def trailing_significand_bits(self) -> int:
        """Trailing significand field width `t`."""
        return _FORMAT_FIELDS[self][1]

    @property
    def bits(self) -> int:
        """Total encoded interchange width in bits."""
        return 1 + self.exponent_bits + self.trailing_significand_bits

    @property
    def bias(self) -> int:
        """Exponent bias."""
        return (1 << (self.exponent_bits - 1)) - 1

    def encoding(self, sign: int, exponent: int, trailing: int) -> int:
        """Pack sign bit `S`, biased exponent `E`, and trailing significand `T`."""
        return sign << (self.bits - 1) | exponent << self.trailing_significand_bits | trailing

    @property
    def special_exponent(self) -> int:
        """All-ones biased exponent used for infinities and NaNs."""
        return (1 << self.exponent_bits) - 1

    @property
    def default_nan(self) -> int:
        """Canonical default quiet NaN bit encoding."""
        return self.encoding(0, self.special_exponent, 1 << (self.trailing_significand_bits - 1))

    def special_encodings(self) -> tuple[tuple[str, int], ...]:
        """Return `(special_value_key, bit_encoding)` pairs for IEEE 754 special values."""
        max_trail = (1 << self.trailing_significand_bits) - 1
        return (
            ("pos_zero", self.encoding(0, 0, 0)),
            ("neg_zero", self.encoding(1, 0, 0)),
            ("min_subnormal", self.encoding(0, 0, 1)),
            ("max_subnormal", self.encoding(0, 0, max_trail)),
            ("min_normal", self.encoding(0, 1, 0)),
            ("one", self.encoding(0, self.bias, 0)),
            ("max_finite", self.encoding(0, self.special_exponent - 1, max_trail)),
            ("pos_inf", self.encoding(0, self.special_exponent, 0)),
            ("neg_inf", self.encoding(1, self.special_exponent, 0)),
            ("default_nan", self.default_nan),
        )


_FORMAT_FIELDS: dict[FloatFormat, tuple[int, int]] = {
    FloatFormat.BINARY16: (5, 10),
    FloatFormat.BINARY32: (8, 23),
    FloatFormat.BINARY64: (11, 52),
}


class FloatSizeMixin(BaseModel):
    """`Size` schema extension attaching an optional `FloatFormat` (U-089)."""

    format: FloatFormat | None = None


def check_fp_sizes(spec: Spec) -> None:
    """Verify every `Size` with a floating-point `format` matches its byte bit-width."""
    for entity in spec.entities.values():
        if isinstance(entity, Size) and isinstance(entity, FloatSizeMixin) and entity.format is not None:
            if entity.bits != entity.format.bits:
                raise LoadError(
                    f"{entity.path}: size width {entity.bits} bits does not match "
                    f"{entity.format.value} ({entity.format.bits} bits)",
                    file=entity.source_file,
                )
