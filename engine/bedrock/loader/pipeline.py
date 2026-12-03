"""The order every specification loads its declarations in."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from bedrock.entity import spread_tbd
from bedrock.loader.addition import apply_additions
from bedrock.loader.context import LoadContext
from bedrock.loader.kind import CollectionKind, Kind, Owner
from bedrock.loader.prose import check_prose
from bedrock.loader.references import resolve_all
from bedrock.loader.registration import check_collection, check_keys
from bedrock.loader.value_tables import check_value_tables


def load_owners[O: Owner](
    context: LoadContext,
    owners: Sequence[O],
    kinds: Sequence[tuple[str, Kind[O, Any]]],
    *,
    check: bool = True,
) -> dict[str, dict[Kind[O, Any], Any]]:
    """Each owner's content of each kind, by owner path and then in kind order. kinds pairs each kind with the path of
    the owner that contributes it; an owner reads a kind when that owner is visible to it.

    The load goes kind by kind across the owners, so that a kind can look up the declarations of the kinds before it;
    the additions the files of a kind make are applied before the next kind. Then the references resolve and tbd
    spreads to what a tbd declaration holds. With check, the value tables, the prose, the keys and each kind's own
    checks follow, in that order. Without it, a declaration that only a check rejects still loads.
    """
    contents: dict[str, dict[Kind[O, Any], Any]] = {owner.path: {} for owner in owners}
    for origin, kind in kinds:
        for owner in owners:
            if origin in context.visible(owner.path):
                content = kind.load(context, owner)
                if content is not None:
                    contents[owner.path][kind] = content
        apply_additions(context)
    resolve_all(context)
    spread_tbd(entity for entity in context.registry if context.registry.origin(entity.path) in contents)
    if not check:
        return contents
    check_value_tables(context)
    check_prose(context)
    for owner in owners:
        for kind, content in contents[owner.path].items():
            if isinstance(kind, CollectionKind):
                check_collection(context, content, kind.annotation, owner, content.path)
            else:
                check_keys(context, content, content.path, owner)
    for owner in owners:
        for kind, content in contents[owner.path].items():
            kind.check(context, owner, content)
    return contents
