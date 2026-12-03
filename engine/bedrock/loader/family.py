from __future__ import annotations

from collections.abc import Container, Hashable
from typing import get_args

from pydantic import BaseModel

from bedrock.errors import LoadError


class Family[T]:
    """An open set of T that owners contribute to. A key picks one item; an owner sees what visible owners added."""

    def __init__(self, name: str) -> None:
        self.name = name
        self._items: dict[Hashable, tuple[str, T]] = {}

    def add(self, origin: str, key: Hashable, item: T) -> None:
        existing = self._items.get(key)
        if existing is not None and existing[1] is not item:
            raise LoadError(f"{origin}: {self.name} {key} is also defined by {existing[0]}")
        self._items[key] = (origin, item)

    def visible(self, origins: Container[str]) -> dict[Hashable, T]:
        return {key: item for key, (origin, item) in self._items.items() if origin in origins}

    def items(self) -> list[tuple[str, Hashable, T]]:
        return [(origin, key, item) for key, (origin, item) in self._items.items()]


def kind_literal(model: type[BaseModel]) -> str:
    """The one value the kind field of model takes, the key its family member is found by."""
    (kind,) = get_args(model.model_fields["kind"].annotation)
    return str(kind)
