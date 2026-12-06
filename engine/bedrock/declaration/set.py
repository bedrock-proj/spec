"""A set of scalars: a scalar, a range, a list of scalars, or a list of all three."""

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
