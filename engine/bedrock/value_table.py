"""Tables of named values: each row gives a value a name. Values not listed are reserved."""

from __future__ import annotations

from pydantic import Field

from bedrock.collection import Collection
from bedrock.entity import Entity
from bedrock.errors import LoadError
from bedrock.key.keys import Keys
from bedrock.key.name import Name
from bedrock.key.number import Number
from bedrock.key.space import KeySpace
from bedrock.loader.context import LoadContext


class TableValue(Entity):
    """One named value. Its path is <table path>#<name>."""

    value: int = Field(ge=0)
    description: str

    @property
    def names(self) -> tuple[str, ...]:
        """Every spelling of the row; a table checks that no two rows share one."""
        return (self.name,)


class ValueTable[V: TableValue](Entity):
    rows: Collection[Keys[Name, Number], V]

    @property
    def width(self) -> int:
        """Bits needed for the largest value."""
        return max(max(row.value for row in self.rows).bit_length(), 1)

    @property
    def values(self) -> dict[str, int]:
        """Row name to value."""
        return {row.name: row.value for row in self.rows}

    def register(self, context: LoadContext, path: str) -> None:
        context.registry.add(self, path)
        for row in self.rows:
            context.registry.add(row, f"{path}#{row.name}")

    def check(self) -> None:
        """At least one row; names (with their other spellings) and values do not repeat."""
        if not len(self.rows):
            raise LoadError(f"{self.path}: a value table needs at least one row")
        names: KeySpace[Name] = KeySpace(f"{self.path} names")
        values: KeySpace[Number] = KeySpace(f"{self.path} values")
        for row in self.rows:
            values.add(Number(row.value, row.value), row.path)
            for name in row.names:
                names.add(Name(name), row.path)
