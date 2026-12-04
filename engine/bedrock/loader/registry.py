from __future__ import annotations

from collections.abc import Iterator
from typing import overload

from bedrock.entity import Entity
from bedrock.errors import LoadError


class Registry:
    """path -> Entity, one entity per path, with the path of the owner (a unit) that declared each entity and the
    declaration that holds it.

    The holder of an entity is the declaration whose file, member directory or attached file it is in, or the unit
    whose collection it is a member of. A member another unit adds to a declaration is held by that declaration and
    declared by the adding unit (U-108). A unit has no holder, and neither has a declaration that an owner outside the
    registry (the ELF ABI, the C ABI) holds.
    """

    def __init__(self) -> None:
        self._entities: dict[str, Entity] = {}
        self._origins: dict[str, str] = {}
        self._parents: dict[str, Entity | None] = {}

    def add(self, entity: Entity, path: str, origin: str, parent: Entity | None) -> None:
        if path in self._entities:
            raise LoadError(f"{path}: a declaration with this path already exists")
        entity._path = path
        self._entities[path] = entity
        self._origins[path] = origin
        self._parents[path] = parent

    @overload
    def get(self, path: str) -> Entity | None: ...

    @overload
    def get[E: Entity](self, path: str, kind: type[E]) -> E: ...

    def get[E: Entity](self, path: str, kind: type[E] | None = None) -> Entity | E | None:
        """The entity at path. With kind, the entity must be there and be of type kind."""
        found = self._entities.get(path)
        if kind is None:
            return found
        if not isinstance(found, kind):
            what = type(found).__name__ if found is not None else "nothing"
            raise LoadError(f"{path}: {what} is declared there, not {kind.__name__}")
        return found

    def origin(self, path: str) -> str:
        """The path of the owner that declared the entity at path."""
        return self._origins[path]

    @overload
    def parent(self, entity: Entity) -> Entity | None: ...

    @overload
    def parent[E: Entity](self, entity: Entity, kind: type[E]) -> E: ...

    def parent[E: Entity](self, entity: Entity, kind: type[E] | None = None) -> Entity | E | None:
        """What holds entity; None when nothing in the registry does. With kind, a holder of type kind must."""
        found = self._parents[entity.path]
        if kind is None:
            return found
        if not isinstance(found, kind):
            what = found.path if found is not None else "nothing in the registry"
            raise LoadError(f"{entity.path}: {what} holds it, not a {kind.__name__}")
        return found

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
