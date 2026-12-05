"""Set notation of declarations: one value, a range, or a list that mixes them (U-286, U-287)."""

from collections.abc import Sequence
from typing import Annotated, Self

from pydantic import BaseModel, ConfigDict, Field, RootModel, field_validator, model_validator


class Range[E](BaseModel):
    """The values from `start` through `end` in the order of a domain. Without `end`, through the end of the domain."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    start: E
    end: E | None = None

    @model_validator(mode="after")
    def _not_one_value(self) -> Self:
        if self.end == self.start:
            raise ValueError("one value is written as the value, not as a range")
        return self

    def positions(self, domain: Sequence[E]) -> range:
        first = _position(domain, self.start)
        last = len(domain) - 1 if self.end is None else _position(domain, self.end)
        if last < first:
            raise ValueError(f"range start {self.start!r} comes after its end {self.end!r}")
        return range(first, last + 1)


class Set[E](RootModel[Annotated[tuple[E | Range[E], ...], Field(min_length=1)]]):
    """Values of one domain. The domain comes from the place that holds the set."""

    model_config = ConfigDict(frozen=True, strict=True)

    @field_validator("root", mode="before")
    @classmethod
    def _as_items(cls, raw: object) -> object:
        return tuple(raw) if isinstance(raw, list) else (raw,)

    def runs(self, domain: Sequence[E]) -> tuple[Sequence[E], ...]:
        """The members as contiguous runs of the domain, in domain order. Two items may not cover one value."""
        spans = sorted(
            (item.positions(domain) if isinstance(item, Range) else _single(domain, item) for item in self.root),
            key=lambda span: span.start,
        )
        merged = [spans[0]]
        for span in spans[1:]:
            last = merged[-1]
            if span.start < last.stop:
                raise ValueError(f"{domain[span.start]!r} appears twice in the set")
            merged[-1:] = [range(last.start, span.stop)] if span.start == last.stop else [last, span]
        return tuple(domain[span.start : span.stop] for span in merged)


def _single[E](domain: Sequence[E], value: E) -> range:
    first = _position(domain, value)
    return range(first, first + 1)


def _position[E](domain: Sequence[E], value: E) -> int:
    try:
        return domain.index(value)
    except ValueError:
        raise ValueError(f"{value!r} is not in the domain") from None
