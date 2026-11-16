from __future__ import annotations

from collections.abc import Iterator
from typing import Any

from pydantic import BaseModel

from bedrock.collection import Collection
from bedrock.errors import LoadError
from bedrock.loader.registry import Registry
from bedrock.ref import Ref


def iter_refs(value: object) -> Iterator[Ref[Any]]:
    """Every Ref inside a model, collection, list or map."""
    if isinstance(value, Ref):
        yield value
    elif isinstance(value, BaseModel):
        for name in type(value).model_fields:
            yield from iter_refs(getattr(value, name))
    elif isinstance(value, (Collection, list, tuple)):
        for item in value:
            yield from iter_refs(item)
    elif isinstance(value, dict):
        for item in value.values():
            yield from iter_refs(item)


def resolve_all(registry: Registry) -> None:
    """Resolve every reference held by a registered entity."""
    for entity in registry:
        for ref in iter_refs(entity):
            try:
                ref.resolve(registry)
            except LoadError as error:
                raise LoadError(f"{entity.path}: {error}") from None
