from __future__ import annotations

from collections.abc import Iterator

from bedrock.entity import Entity
from bedrock.errors import LoadError


class Registry:
    """path -> Entity, one entity per path."""

    def __init__(self) -> None:
        self._entities: dict[str, Entity] = {}

    def add(self, entity: Entity, path: str) -> None:
        if path in self._entities:
            raise LoadError(f"{path}: a declaration with this path already exists")
        entity._path = path
        self._entities[path] = entity

    def get(self, path: str) -> Entity | None:
        return self._entities.get(path)

    def __iter__(self) -> Iterator[Entity]:
        return iter(self._entities.values())
