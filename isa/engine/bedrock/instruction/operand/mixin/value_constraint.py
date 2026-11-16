from __future__ import annotations

from collections.abc import Mapping
from typing import Self

from pydantic import BaseModel, model_validator

from bedrock.constraint_reason import ConstraintReason
from bedrock.errors import LoadError
from bedrock.ref import Ref
from bedrock.value_set import ValueRange, ValueSet


class ValueConstraintMixin(BaseModel):
    """The values an encoding takes for this operand: only allowed, or all but excluded; reason says why."""

    name: str
    allowed: ValueSet | None = None
    excluded: ValueSet | None = None
    reason: Ref[ConstraintReason] | None = None

    @model_validator(mode="after")
    def _one_constraint(self) -> Self:
        if self.allowed is not None and self.excluded is not None:
            raise ValueError("an operand takes allowed or excluded, not both")
        if self.reason is not None and self.allowed is None and self.excluded is None:
            raise ValueError("reason explains allowed or excluded values")
        return self

    def field_values(self, letter: str, width: int, where: str) -> frozenset[int] | None:
        return self.constrained_values(None, width, f"{where}: {self.name}")

    def constrained_values(self, table: Mapping[str, int] | None, width: int, what: str) -> frozenset[int] | None:
        """A table's values or the whole field, narrowed by allowed or excluded; None is every field value."""
        if self.allowed is not None:
            return frozenset(_value_set(self.allowed, table, what))
        values = set(table.values()) if table is not None else None
        if self.excluded is not None:
            values = (values if values is not None else set(range(1 << width))) - _value_set(self.excluded, table, what)
        return frozenset(values) if values is not None else None


def _value_set(items: ValueSet, table: Mapping[str, int] | None, what: str) -> set[int]:
    values: set[int] = set()
    for item in items:
        if isinstance(item, ValueRange):
            values.update(range(item.start, item.end + 1))
        elif table is None:
            raise LoadError(f"{what} has no value table, so it names values only by range")
        elif item in table:
            values.add(table[item])
        else:
            raise LoadError(f"{what} names {item}, which is not in its table")
    return values
