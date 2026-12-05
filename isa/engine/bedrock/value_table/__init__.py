"""Named value encoding tables and rows (D5)."""

from __future__ import annotations

from typing import ClassVar, Self

from pydantic import Field, model_validator

from bedrock.declaration.entity import Entity
from bedrock.declaration.specification import Spec


class Row(Entity):
    """One named integer encoding inside a `ValueTable`."""

    value: int = Field(ge=0)

    @property
    def is_architectural_name(self) -> bool:
        return True

    def names(self) -> tuple[str, ...]:
        """All architectural spellings referencing this row."""
        return (self.identity,)


class ValueTable[R: Row](Entity):
    """Ordered mapping from integer values to architectural names (D5)."""

    syntax_place: ClassVar[str] = "list"

    rows: tuple[R, ...] = Field(min_length=1)

    @model_validator(mode="after")
    def _validate_unique_entries(self) -> Self:
        seen_values: set[int] = set()
        seen_names: set[str] = set()
        for row in self.rows:
            if row.value in seen_values:
                raise ValueError(f"duplicate value {row.value} in table {self.name!r}")
            seen_values.add(row.value)
            for name in row.names():
                if name in seen_names:
                    raise ValueError(f"duplicate entry name {name!r} in table {self.name!r}")
                seen_names.add(name)
        return self

    @property
    def is_architectural_name(self) -> bool:
        return self.identifier is None

    @property
    def width(self) -> int:
        """Minimum bit width required to encode all row values."""
        max_value = max(row.value for row in self.rows)
        return max(1, max_value.bit_length())

    @property
    def values(self) -> dict[str, int]:
        """All architectural spellings mapped to their integer encodings."""
        return {name: row.value for row in self.rows for name in row.names()}

    def by_value(self, value: int) -> R | None:
        return next((row for row in self.rows if row.value == value), None)

    def by_name(self, name: str) -> R | None:
        return next((row for row in self.rows if name in row.names()), None)

    def register_rows(self, spec: Spec) -> None:
        """Bind each row as an addressable member `#<identity>` of this table."""
        for row in self.rows:
            row.bind_location(self.path.member(row.identity), self.source_file, self.owner_path)
            spec.register(row)
