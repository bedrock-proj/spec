"""Paths and keys of loaded declarations: paths when they are loaded, keys once references are resolved."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel

from bedrock.attachment import AttachmentOwnerMixin
from bedrock.collection import Collection, KeySpec
from bedrock.collection.emits_keys import EmitsKeysMixin
from bedrock.collection.layout import IN_FILE
from bedrock.entity import Entity
from bedrock.key.scope import CollectionScope
from bedrock.loader.context import LoadContext


def register(context: LoadContext, entity: Entity, path: str, origin: str, parent: Entity | None) -> None:
    """The entity, held by parent, and the entities of its in-file collections, which take paths under it."""
    context.registry.add(entity, path, origin, parent)
    for name in type(entity).model_fields:
        value = getattr(entity, name)
        if isinstance(value, Collection) and value.layout is IN_FILE:
            value.path = entity.path
            for member in value:
                if isinstance(member, Entity):
                    register(context, member, value.member_path(member.identity), origin, entity)


def check_keys(context: LoadContext, model: BaseModel, where: str, parent: Any) -> None:
    """The keys of every collection inside the model, then the keys the model emits. Needs resolved references."""
    for name, info in type(model).model_fields.items():
        value = getattr(model, name)
        if isinstance(value, Collection):
            check_collection(context, value, info.annotation, model, f"{where} {name}")
        elif isinstance(value, BaseModel):
            check_keys(context, value, where, model)
        elif isinstance(value, list):
            for item in value:
                if isinstance(item, BaseModel):
                    check_keys(context, item, where, model)
    if isinstance(model, AttachmentOwnerMixin):
        for attached in model.attached():
            check_keys(context, attached, attached.path, model)
    if isinstance(model, EmitsKeysMixin):
        for emitted in model.emitted_keys(context, parent, where):
            context.space(emitted.scope, emitted.owner, emitted.key.noun).add(emitted.key, emitted.where)


def check_collection(
    context: LoadContext, collection: Collection[Any, Any], annotation: Any, owner: Any, where: str
) -> None:
    """Each member's keys in the scopes the collection type names; a collection scope is this collection's own."""
    specs = KeySpec.parse(annotation)
    scope_owner = collection.path or where
    for position, (label, member) in enumerate(zip(collection.labels(), collection, strict=True)):
        member_where = member.path if isinstance(member, Entity) else f"{scope_owner} {label or position}"
        for spec in specs:
            space = context.space(spec.scope, scope_owner if spec.scope is CollectionScope else None, spec.key.noun)
            for key in spec.key.of(member, label, position, owner, spec.width):
                space.add(key, member_where)
        if isinstance(member, BaseModel):
            check_keys(context, member, member_where, owner)
