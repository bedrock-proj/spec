"""Tables of named values: each row gives a value its names. Values not listed are reserved."""

from __future__ import annotations

from bedrock.collection import Collection
from bedrock.entity import Entity
from bedrock.errors import LoadError
from bedrock.key.keys import Keys
from bedrock.key.name import Name
from bedrock.key.number import Number
from bedrock.key.scope import CollectionScope
from bedrock.value_table.row import ValueRow


class ValueTable[V: ValueRow](Entity):
    rows: Collection[Keys[Name[CollectionScope], Number[int, CollectionScope]], V]

    @property
    def width(self) -> int:
        """Bits needed for the largest value."""
        return max(max(row.value for row in self.rows).bit_length(), 1)

    @property
    def values(self) -> dict[str, int]:
        """Each name of a row (its other spellings included) to the row's value. Needs resolved references."""
        return {name: row.value for row in self.rows for name in row.names()}

    def check(self) -> None:
        if not len(self.rows):
            raise LoadError(f"{self.path}: a value table needs at least one row")
