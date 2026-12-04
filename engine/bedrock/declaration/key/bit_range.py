"""Bit-range key (`msb..lsb`) for register, control-register, and layout fields."""

from __future__ import annotations

from dataclasses import dataclass

from bedrock.declaration.error import LoadError
from bedrock.declaration.key import Key


@dataclass(frozen=True)
class BitRange(Key[tuple[int, int]]):
    """Contiguous inclusive bit slice `[lsb, msb]` (`msb >= lsb >= 0`)."""

    msb: int
    lsb: int

    def __post_init__(self) -> None:
        if self.lsb < 0 or self.msb < self.lsb:
            raise ValueError(f"invalid bit range {self.msb}:{self.lsb}")

    @property
    def width(self) -> int:
        return self.msb - self.lsb + 1

    def check_within(self, total_bits: int, *, where: str | None = None) -> None:
        """Verify this bit range fits inside a container of total_bits bits."""
        if self.msb >= total_bits:
            raise LoadError(f"bit range {self.describe()} exceeds {total_bits}-bit width", path=where)

    def overlaps(self, other: BitRange) -> bool:
        return self.lsb <= other.msb and other.lsb <= self.msb

    def describe(self) -> str:
        return str(self.lsb) if self.msb == self.lsb else f"{self.msb}:{self.lsb}"
