from __future__ import annotations

from collections.abc import Iterator

from bedrock.entity import Entity
from bedrock.errors import LoadError


class Registry:
    """path -> Entity, one entity per path, and the path of the owner (a unit) that declared each entity."""

    def __init__(self) -> None:
        self._entities: dict[str, Entity] = {}
        self._origins: dict[str, str] = {}

    def add(self, entity: Entity, path: str, origin: str) -> None:
        if path in self._entities:
            raise LoadError(f"{path}: a declaration with this path already exists")
        entity._path = path
        self._entities[path] = entity
        self._origins[path] = origin

    def get(self, path: str) -> Entity | None:
        return self._entities.get(path)

    def origin(self, path: str) -> str:
        """The path of the owner that declared the entity at path."""
        return self._origins[path]

    def __iter__(self) -> Iterator[Entity]:
        return iter(self._entities.values())

    def all[E](self, kind: type[E]) -> list[E]:
        """The entities of type kind, in the order they were registered."""
        return [entity for entity in self._entities.values() if isinstance(entity, kind)]

    def one[E](self, kind: type[E]) -> E:
        """The one entity of type kind; the spec declares exactly one."""
        found = self.all(kind)
        if len(found) != 1:
            paths = [path for path, entity in self._entities.items() if isinstance(entity, kind)]
            raise LoadError(f"{', '.join(paths) or 'the spec'}: one {kind.__name__} is declared, not {len(found)}")
        return found[0]
