"""Integer and inclusive integer-range keys (`Number[W]`)."""

from __future__ import annotations

from dataclasses import dataclass

from bedrock.declaration.key import Key


@dataclass(frozen=True)
class Number(Key[int]):
    """Single integer or inclusive integer range `[value, stop]` optionally bounded by bit width."""

    value: int
    end: int | None = None
    width: int | None = None

    def __post_init__(self) -> None:
        high = self.value if self.end is None else self.end
        if self.value > high:
            raise ValueError(f"number range start {self.value} exceeds end {high}")
        if self.width is not None:
            if self.width <= 0:
                raise ValueError(f"number bit width must be positive, got {self.width}")
            limit = 1 << self.width
            if self.value < 0 or high >= limit:
                raise ValueError(f"number {self.describe()} does not fit in {self.width} bits")

    @property
    def stop(self) -> int:
        return self.value if self.end is None else self.end

    def overlaps(self, other: Number) -> bool:
        return self.value <= other.stop and other.value <= self.stop

    def describe(self) -> str:
        if self.end is None or self.end == self.value:
            return str(self.value)
        return f"{self.value}..{self.end}"
