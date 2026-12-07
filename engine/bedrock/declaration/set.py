"""A set of scalars: a scalar, a range, a list of scalars, or a list of all three."""

from collections.abc import Sequence
from typing import Annotated, cast

from pydantic import Strict, model_validator

from bedrock.declaration.main import Declaration
from bedrock.declaration.range import InclusiveRangeDeclaration

# YAML writes a set as a list. Strict mode takes only a real set, so the set itself is lax; its members stay strict.
type _Members[MemberT] = Annotated[frozenset[MemberT], Strict(False)]


class ScalarSetDeclaration[ScalarT](Declaration):
    """The scalars a YAML set names, split by how each member is written. A list inside the list is a set of its own."""

    values: _Members[ScalarT] = frozenset()
    ranges: _Members[InclusiveRangeDeclaration[ScalarT]] = frozenset()
    sets: _Members["ScalarSetDeclaration[ScalarT]"] = frozenset()

    @model_validator(mode="before")
    @classmethod
    def _split(cls, data: object) -> object:
        # Keyword construction hands over the fields themselves; a range always has `start`.
        if isinstance(data, dict) and "start" not in data:
            return cast(object, data)
        items: list[object] = cast(list[object], data) if isinstance(data, list) else [data]
        members: dict[str, list[object]] = {"values": [], "ranges": [], "sets": []}
        for item in items:
            if isinstance(item, dict):
                members["ranges"].append(cast(object, item))
            elif isinstance(item, list):
                members["sets"].append(cast(object, item))
            else:
                members["values"].append(item)
        return members

    def expand(self, domain: Sequence[ScalarT]) -> tuple[list[ScalarT], list[ScalarT]]:
        """The members of `domain` this set names, in `domain`'s order, and the scalars it names that `domain` lacks. A
        range runs in `domain`'s order from `start` to `end`, or to the last member without `end`."""
        chosen: set[ScalarT] = set()
        missing: list[ScalarT] = [value for value in self.values if value not in domain]
        chosen.update(value for value in self.values if value in domain)
        for range_ in self.ranges:
            ends = [range_.start] if range_.end is None else [range_.start, range_.end]
            absent = [end for end in ends if end not in domain]
            if absent:
                missing.extend(absent)
                continue
            first = domain.index(range_.start)
            last = len(domain) - 1 if range_.end is None else domain.index(range_.end)
            if last < first:
                missing.append(range_.start)
            chosen.update(domain[first : last + 1])
        for inner in self.sets:
            members, absent = inner.expand(domain)
            chosen.update(members)
            missing.extend(absent)
        return [member for member in domain if member in chosen], missing
