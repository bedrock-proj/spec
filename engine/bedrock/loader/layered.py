"""Loading a specification's declarations on top of another specification's registry, which they point into by path."""

from __future__ import annotations

from typing import Any

from bedrock.collection import Collection
from bedrock.entity import spread_tbd
from bedrock.loader.context import LoadContext
from bedrock.loader.kind import CollectionKind, Kind, Owner, check_prose
from bedrock.loader.references import resolve_all
from bedrock.loader.registration import check_collection, check_keys


def load_layer[O: Owner](context: LoadContext, owner: O, kinds: tuple[Kind[O, Any], ...]) -> dict[Kind[O, Any], Any]:
    """Each kind's content under owner, in kind order, after the references resolve and every check passes."""
    contents: dict[Kind[O, Any], Any] = {}
    for kind in kinds:
        content = kind.load(context, owner)
        if content is not None:
            contents[kind] = content
    resolve_all(context)
    spread_tbd(entity for entity in context.registry if context.registry.origin(entity.path) == owner.path)
    check_prose(context)
    for kind, content in contents.items():
        if isinstance(kind, CollectionKind):
            check_collection(context, content, kind.annotation, owner, content.path)
        elif not isinstance(content, Collection):
            check_keys(context, content, content.path, owner)
    for kind, content in contents.items():
        kind.check(context, owner, content)
    return contents
