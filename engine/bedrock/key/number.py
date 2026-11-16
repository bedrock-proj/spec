from __future__ import annotations

from dataclasses import dataclass

from bedrock.key import Key


@dataclass(frozen=True)
class Number(Key):
    """A single number or the range low..high."""

    low: int
    high: int

    def conflicts(self, other: Number) -> bool:
        return self.low <= other.high and other.low <= self.high

    def __str__(self) -> str:
        return f"{self.low:#x}" if self.low == self.high else f"{self.low:#x}..{self.high:#x}"
