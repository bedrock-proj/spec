"""Loading a specification's declarations on top of another specification's registry, which they point into by path."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from bedrock.loader.context import LoadContext
from bedrock.loader.kind import Kind, Owner
from bedrock.loader.pipeline import load_owners
from bedrock.loader.registry import Registry
from bedrock.spec import Spec


@dataclass(kw_only=True)
class LayeredSpec[O: Owner](Spec):
    """A specification whose declarations are loaded under owner on top of another specification's registry."""

    registry: Registry
    owner: O
    contents: dict[Kind[O, Any], Any] = field(default_factory=dict)

    def content[C](self, kind: Kind[O, C]) -> C | None:
        return self.contents.get(kind)

    def own(self) -> list[Any]:
        """The specification's own declarations, in load order."""
        return [entity for entity in self.registry if self.registry.origin(entity.path) == self.owner.path]


def layer_registry(base: Registry) -> Registry:
    """A registry that holds every declaration of base with its origin and holder, for a specification loaded on top
    of base to add its own to while base keeps only its own.
    """
    registry = Registry()
    for entity in base:
        registry.add(entity, entity.path, base.origin(entity.path), base.parent(entity))
    return registry


def load_layer[O: Owner](context: LoadContext, owner: O, kinds: tuple[Kind[O, Any], ...]) -> dict[Kind[O, Any], Any]:
    """Each kind's content under owner, in kind order, loaded as every specification loads (load_owners) with owner
    the one owner of every kind.
    """
    return load_owners(context, [owner], [(owner.path, kind) for kind in kinds])[owner.path]
