"""Inclusive integer `{start, end}` range declared in YAML."""

from __future__ import annotations

from typing import Self

from pydantic import BaseModel, ConfigDict, model_validator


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
