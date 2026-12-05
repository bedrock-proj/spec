"""Set notation of declarations: one value, a range, or a list that mixes them."""

from collections.abc import Sequence
from typing import Annotated

from pydantic import ConfigDict, Field, RootModel, field_validator

from bedrock.declaration.range import Range, find_index


class Set[E](RootModel[Annotated[tuple[E | Range[E], ...], Field(min_length=1)]]):
    """Values of one domain. The domain comes from the place that holds the set."""

    model_config = ConfigDict(frozen=True, strict=True)

    @field_validator("root", mode="before")
    @classmethod
    def _wrap_single_value(cls, raw: object) -> object:
        return tuple(raw) if isinstance(raw, list) else (raw,)

    def select(self, domain: Sequence[E]) -> tuple[Sequence[E], ...]:
        """The members as contiguous slices of the domain, in domain order. Two items may not cover one value."""
        spans = sorted((_find_item_indices(domain, item) for item in self.root), key=lambda span: span.start)
        merged = [spans[0]]
        for span in spans[1:]:
            last = merged[-1]
            if span.start < last.stop:
                raise ValueError(f"{domain[span.start]!r} appears twice in the set")
            merged[-1:] = [range(last.start, span.stop)] if span.start == last.stop else [last, span]
        return tuple(domain[span.start : span.stop] for span in merged)


def _find_item_indices[E](domain: Sequence[E], item: E | Range[E]) -> range:
    if isinstance(item, Range):
        return item.find_indices(domain)
    first = find_index(domain, item)
    return range(first, first + 1)
