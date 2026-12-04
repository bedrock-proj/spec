"""Inclusive integer `{start, end}` range helper."""

from __future__ import annotations

from typing import Self

from pydantic import BaseModel, ConfigDict, model_validator


def expand_range(start: int, end: int) -> range:
    """Return the inclusive integer range `[start, end]`, checking `start <= end`."""
    if start > end:
        raise ValueError(f"range start {start} exceeds end {end}")
    return range(start, end + 1)


class Range(BaseModel):
    """Inclusive integer bounds `{start, end}` declared in YAML."""

    model_config = ConfigDict(extra="forbid")

    start: int
    end: int

    @model_validator(mode="after")
    def _ordered(self) -> Self:
        if self.start > self.end:
            raise ValueError(f"range start {self.start} exceeds end {self.end}")
        return self

    def expand(self) -> range:
        """Expand this range into a Python inclusive `range`."""
        return range(self.start, self.end + 1)
