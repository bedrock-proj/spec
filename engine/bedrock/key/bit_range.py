from __future__ import annotations

from dataclasses import dataclass

from bedrock.key import Key


@dataclass(frozen=True)
class BitRange(Key):
    msb: int
    lsb: int

    def conflicts(self, other: BitRange) -> bool:
        return self.lsb <= other.msb and other.lsb <= self.msb

    def __str__(self) -> str:
        return f"[{self.msb}:{self.lsb}]"
