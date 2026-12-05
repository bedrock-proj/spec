"""Allowed-value sets declared as explicit item lists, `{start, end}` ranges, or combinations."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from pydantic import GetCoreSchemaHandler
from pydantic_core import core_schema

from bedrock.declaration.error import LoadError
from bedrock.declaration.range import Range


class ValueSet:
    """Ordered unique sequence of allowed integer or string values."""

    def __init__(self, items: Sequence[str | int | Range] | Range) -> None:
        if isinstance(items, Range):
            self._values: tuple[str | int, ...] = tuple(items.expand())
            return
        if not items:
            raise ValueError("value set must not be empty")
        expanded: list[str | int] = []
        seen: set[tuple[type, str | int]] = set()
        for item in items:
            entries: tuple[str | int, ...] = tuple(item.expand()) if isinstance(item, Range) else (item,)
            for entry in entries:
                marker = (bool if isinstance(entry, bool) else type(entry), entry)
                if marker in seen:
                    raise ValueError(f"duplicate item {entry!r} in value set")
                seen.add(marker)
                expanded.append(entry)
        self._values = tuple(expanded)

    def values(self) -> tuple[str | int, ...]:
        """Return the expanded tuple of values in declaration order."""
        return self._values

    def contains(self, value: str | int) -> bool:
        """Return True if value matches any member with the same scalar type."""
        return any(type(item) is type(value) and item == value for item in self._values)

    def __iter__(self) -> Any:
        return iter(self._values)

    def __len__(self) -> int:
        return len(self._values)

    def __repr__(self) -> str:
        return f"ValueSet({list(self._values)!r})"

    def __eq__(self, other: object) -> bool:
        return isinstance(other, ValueSet) and self._values == other._values

    @classmethod
    def __get_pydantic_core_schema__(
        cls,
        _source_type: Any,
        _handler: GetCoreSchemaHandler,
    ) -> core_schema.CoreSchema:
        def _validate(raw: Any) -> ValueSet:
            if isinstance(raw, ValueSet):
                return raw
            if isinstance(raw, dict):
                return cls(Range.model_validate(raw))
            if isinstance(raw, list):
                validated: list[str | int | Range] = []
                for item in raw:
                    if isinstance(item, Range):
                        validated.append(item)
                    elif isinstance(item, dict):
                        validated.append(Range.model_validate(item))
                    elif isinstance(item, bool) or not isinstance(item, (str, int)):
                        raise ValueError(f"value set entries must be str, int, or {{start, end}}, got {item!r}")
                    else:
                        validated.append(item)
                return cls(validated)
            raise ValueError("value set must be a non-empty list or {start, end} mapping")

        return core_schema.no_info_plain_validator_function(_validate)


def resolve_value_set(items: ValueSet, table: Mapping[str, int] | None, what: str) -> frozenset[int]:
    """Resolve every scalar in `items` to integer encodings using `table` for named entries."""
    resolved: set[int] = set()
    for item in items:
        if isinstance(item, int):
            resolved.add(item)
        elif table is None:
            raise LoadError(f"{what}: named value {item!r} requires a value table")
        elif item in table:
            resolved.add(table[item])
        else:
            raise LoadError(f"{what}: {item!r} is not in its value table")
    return frozenset(resolved)


def constrain_values(
    table: Mapping[str, int] | None,
    width: int,
    *,
    allowed: ValueSet | None,
    excluded: ValueSet | None,
    what: str,
) -> frozenset[int] | None:
    """Compute permitted integer encodings from `table`/`width` constrained by `allowed` or `excluded`."""
    if allowed is not None and excluded is not None:
        raise LoadError(f"{what}: cannot specify both allowed and excluded")
    if allowed is not None:
        return resolve_value_set(allowed, table, what)
    base: set[int] | None = set(table.values()) if table is not None else None
    if excluded is not None:
        pool = base if base is not None else set(range(1 << width))
        return frozenset(pool - resolve_value_set(excluded, table, what))
    return frozenset(base) if base is not None else None
