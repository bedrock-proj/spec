"""Range of a set: the values from `start` through `end` in the order of a domain."""

from collections.abc import Sequence
from typing import Self

from pydantic import BaseModel, model_validator

from bedrock.declaration.content import CONTENT_CONFIG


class Range[E](BaseModel):
    """The values from `start` through `end` in the order of a domain. Without `end`, through the end of the domain."""

    model_config = CONTENT_CONFIG

    start: E
    end: E | None = None

    @model_validator(mode="after")
    def _reject_equal_ends(self) -> Self:
        if self.end == self.start:
            raise ValueError("one value is written as the value, not as a range")
        return self

    def find_indices(self, domain: Sequence[E]) -> range:
        first = find_index(domain, self.start)
        last = len(domain) - 1 if self.end is None else find_index(domain, self.end)
        if last < first:
            raise ValueError(f"range start {self.start!r} comes after its end {self.end!r}")
        return range(first, last + 1)


def find_index[E](domain: Sequence[E], value: E) -> int:
    try:
        return domain.index(value)
    except ValueError:
        raise ValueError(f"{value!r} is not in the domain") from None
