"""Ordered key-checked declaration collections (`Collection[K, E]`)."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from typing import Any

from pydantic import GetCoreSchemaHandler
from pydantic_core import core_schema

from bedrock.declaration.entity import Entity
from bedrock.declaration.key import Key, KeySpace
from bedrock.declaration.key.name import Name
from bedrock.declaration.path import Path


class Collection[K: Key[Any], E: Entity]:
    """Ordered collection of same-typed declarations whose keys do not collide (U-056)."""

    def __init__(self, path: Path, element_type: type[E], *, key_space: KeySpace[K] | None = None) -> None:
        self.path = path
        self.element_type = element_type
        self._elements: list[E] = []
        self._keys: KeySpace[K] = key_space if key_space is not None else KeySpace(str(path))

    @property
    def elements(self) -> tuple[E, ...]:
        return tuple(self._elements)

    def add(self, element: E, key: K) -> None:
        """Append element after asserting key does not collide in this collection's key space."""
        self._keys.add(key, element.path)
        self._elements.append(element)

    def __iter__(self) -> Iterator[E]:
        return iter(self._elements)

    def __len__(self) -> int:
        return len(self._elements)

    def __getitem__(self, index: int) -> E:
        return self._elements[index]

    def __bool__(self) -> bool:
        return bool(self._elements)

    @classmethod
    def __get_pydantic_core_schema__(
        cls,
        _source_type: Any,
        _handler: GetCoreSchemaHandler,
    ) -> core_schema.CoreSchema:
        return core_schema.is_instance_schema(cls)


def empty_collection[E: Entity](section: str, element_type: type[E]) -> Collection[Name, E]:
    """Create an empty `Collection[Name, E]` rooted at `section`."""
    return Collection(Path.parse(section), element_type)


def collection_from_mapping[E: Entity](
    raw: object,
    *,
    section: str,
    element_type: type[E],
    source_file: str,
    owner_path: Path | None = None,
    build: Callable[[str, dict[str, Any]], E] | None = None,
) -> Collection[Name, E]:
    """Parse a YAML mapping `{KEY: {...}}` into a `Collection[Name, E]`."""
    if isinstance(raw, Collection):
        return raw
    if not isinstance(raw, dict):
        raise ValueError(f"{section} must be a YAML mapping")
    collection = empty_collection(section, element_type)
    owner = owner_path if owner_path is not None else Path.parse("isa")
    for key, body in raw.items():
        if not isinstance(body, dict):
            raise ValueError(f"{section} entry {key!r} must be a YAML mapping")
        member = build(key, body) if build is not None else element_type.model_validate({"name": key, **body})
        member.bind_location(collection.path.child(member.identity), source_file, owner)
        collection.add(member, Name(member.identity))
    return collection
