"""Allowed-value sets declared as explicit item lists or `{start, end}` ranges."""

from __future__ import annotations

from typing import Any

from pydantic import GetCoreSchemaHandler
from pydantic_core import core_schema

from bedrock.declaration.range import Range


class ValueSet:
    """Ordered unique sequence of allowed integer or string values."""

    def __init__(self, items: list[str | int] | Range) -> None:
        if isinstance(items, Range):
            self._values: tuple[str | int, ...] = tuple(items.expand())
        else:
            if not items:
                raise ValueError("value set must not be empty")
            seen: set[tuple[type, str | int]] = set()
            for item in items:
                marker = (bool if isinstance(item, bool) else type(item), item)
                if marker in seen:
                    raise ValueError(f"duplicate item {item!r} in value set")
                seen.add(marker)
            self._values = tuple(items)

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
                validated: list[str | int] = []
                for item in raw:
                    if isinstance(item, bool) or not isinstance(item, (str, int)):
                        raise ValueError(f"value set entries must be str or int, got {item!r}")
                    validated.append(item)
                return cls(validated)
            raise ValueError("value set must be a non-empty list or {start, end} mapping")

        return core_schema.no_info_plain_validator_function(_validate)
