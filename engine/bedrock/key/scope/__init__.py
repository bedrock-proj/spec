from __future__ import annotations

from typing import Any

from bedrock.errors import LoadError


class KeyScope:
    """The range in which keys must not conflict."""


class CollectionScope(KeyScope):
    """One collection, members other units added to it included."""


class KeySpace:
    """The keys added to one scope so far."""

    def __init__(self, name: str) -> None:
        self.name = name
        self._entries: list[tuple[Any, str]] = []

    def add(self, key: Any, where: str) -> None:
        for existing, existing_where in self._entries:
            if key.conflicts(existing):
                raise LoadError(f"{where}: key {key} in {self.name} conflicts with {existing} at {existing_where}")
        self._entries.append((key, where))
