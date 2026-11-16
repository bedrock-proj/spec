from __future__ import annotations

from typing import TypeVar

from bedrock.errors import LoadError
from bedrock.key import Key

K = TypeVar("K", bound=Key)


class KeySpace[K: Key]:
    """One scope in which keys must not conflict."""

    def __init__(self, name: str) -> None:
        self.name = name
        self._entries: list[tuple[K, str]] = []

    def add(self, key: K, where: str) -> None:
        for existing, existing_where in self._entries:
            if key.conflicts(existing):
                raise LoadError(f"{where}: key {key} in {self.name} conflicts with {existing} at {existing_where}")
        self._entries.append((key, where))


class KeySpaces:
    """Named spaces. Every collection that uses a name shares that space."""

    def __init__(self) -> None:
        self._spaces: dict[str, KeySpace[Key]] = {}

    def __getitem__(self, name: str) -> KeySpace[Key]:
        if name not in self._spaces:
            self._spaces[name] = KeySpace(name)
        return self._spaces[name]
