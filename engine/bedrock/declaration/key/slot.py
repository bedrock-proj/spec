"""Slot-range key for record and payload slot layouts."""

from __future__ import annotations

from dataclasses import dataclass

from bedrock.declaration.key import Key


@dataclass(frozen=True)
class Slot(Key[tuple[int, int]]):
    """Contiguous slot range starting at `start` covering `count` slots."""

    start: int
    count: int = 1

    def __post_init__(self) -> None:
        if self.start < 0 or self.count < 1:
            raise ValueError(f"invalid slot range start={self.start}, count={self.count}")

    @property
    def end(self) -> int:
        """Inclusive last slot index."""
        return self.start + self.count - 1

    def overlaps(self, other: Slot) -> bool:
        return self.start <= other.end and other.start <= self.end

    def describe(self) -> str:
        return str(self.start) if self.count == 1 else f"{self.start}..{self.end}"
