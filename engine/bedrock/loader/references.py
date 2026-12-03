from __future__ import annotations

from collections.abc import Iterator
from typing import Any

from pydantic import BaseModel

from bedrock.collection import Collection
from bedrock.entity import Entity
from bedrock.errors import LoadError
from bedrock.loader.context import LoadContext
from bedrock.ref import Ref


def _owned_refs(value: object, origin: str, added: dict[int, str], top: bool) -> Iterator[tuple[Ref[Any], str]]:
    """Each Ref with the owner whose visibility it is checked against: a member another owner added is its own."""
    origin = added.get(id(value), origin)
    if isinstance(value, Ref):
        yield value, origin
    elif isinstance(value, BaseModel):
        if isinstance(value, Entity) and not top:
            return
        for name in type(value).model_fields:
            yield from _owned_refs(getattr(value, name), origin, added, False)
    elif isinstance(value, (Collection, list, tuple)):
        for item in value:
            yield from _owned_refs(item, origin, added, False)
    elif isinstance(value, dict):
        for item in value.values():
            yield from _owned_refs(item, origin, added, False)


def resolve_all(context: LoadContext) -> None:
    """Resolve every reference held by a registered entity, then check that it points into a visible owner."""
    registry = context.registry
    for entity in registry:
        for ref, origin in _owned_refs(entity, registry.origin(entity.path), context.added, True):
            try:
                ref.resolve(registry.get(ref.path))
            except LoadError as error:
                raise LoadError(f"{entity.path}: {error}") from None
            target = registry.origin(ref.path)
            if target not in context.visible(origin):
                owner, other = registry.get(origin), registry.get(target)
                raise LoadError(
                    f"{entity.path}: {ref.path} belongs to {other.name if other else target}, "
                    f"which {owner.name if owner else origin} does not depend on"
                )
