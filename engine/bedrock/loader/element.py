"""Reading elements: element files, the members a member-directory collection lists, and the files an element
names beside its own. A file that adds to another declaration is read as an addition, applied later.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, get_args

from bedrock.attachment import AttachmentOwnerMixin
from bedrock.collection import Collection
from bedrock.collection.array import expand_member
from bedrock.collection.layout.directory import DirectoryLayout
from bedrock.entity import Entity
from bedrock.errors import LoadError
from bedrock.loader.context import LoadContext
from bedrock.loader.listing import read_listing
from bedrock.loader.prose import bind_prose
from bedrock.loader.registration import register
from bedrock.path import child_path


def members(context: LoadContext, layout: DirectoryLayout, owner_directory: str) -> list[tuple[str, str]]:
    """(member directory, member file) in listing order. An empty listing lists no members."""
    listing = layout.listing_file(owner_directory)
    found = []
    for item in read_listing(context.root, listing):
        directory, relative = layout.member_file(owner_directory, item)
        if not context.exists(relative):
            raise LoadError(f"{listing}: {relative} for member {item} does not exist")
        found.append((directory, relative))
    return found


@dataclass
class Addition:
    """A file that adds to the declaration at target instead of declaring one (augments: <path>). The target is a
    declaration of the file's element type or an element inside one (<declaration path>#<element>).
    """

    target: str
    data: dict[str, Any]
    relative: str
    directory: str
    origin: str
    element: type[Entity]


def member_type(annotation: Any) -> Any:
    return get_args(annotation)[1]


def load_directory(
    context: LoadContext, layout: DirectoryLayout, directory: str, element: Any, path: str, parent: Any, origin: str
) -> Collection[Any, Any]:
    """The members of a member-directory collection whose path is path, declared by the owner at origin. Additions
    wait in context.additions.
    """
    collection: Collection[Any, Any] = Collection((), ())
    collection.path = path
    collection.layout = layout
    for member_directory, relative in members(context, layout, directory):
        for data in expand_member(context.read(relative), relative):
            member = load_element(context, element, data, relative, member_directory, path, parent, origin)
            if isinstance(member, Addition):
                context.additions.append(member)
            else:
                collection.add(member, member.identity)
    return collection


def load_element(
    context: LoadContext,
    element: Any,
    data: Any,
    relative: str,
    directory: str,
    collection: str,
    parent: Any,
    origin: str,
) -> Entity | Addition:
    """Validates one element file of the owner at origin, registers it at <collection>/<name> and loads its member
    directories.
    """
    found = _read_element(context, element, data, relative, directory, parent, origin)
    if isinstance(found, Entity):
        # An owner outside the registry (the ELF ABI, the C ABI) holds its declarations without being an entity.
        holder = parent if isinstance(parent, Entity) else None
        place_element(context, found, child_path(collection, found.identity), origin, holder, directory, relative)
    return found


def _read_element(
    context: LoadContext, element: Any, data: Any, relative: str, directory: str, parent: Any, origin: str
) -> Entity | Addition:
    """The declaration one element file of the owner at origin holds, not yet registered, or the addition it makes.

    element.select may pick a subtype from the data and the parent. A child collection is a field the element type
    lists in children; its members are in member directories, not in the element file.
    """
    if isinstance(data, dict) and "augments" in data:
        if not isinstance(data["augments"], str):
            raise LoadError(f"{relative}: augments names the path of the declaration it adds to")
        return Addition(data["augments"], data, relative, directory, origin, element)
    chosen = element.select(data, parent, context, origin, relative)
    children = chosen.children
    if isinstance(data, dict) and (written := sorted(set(children) & set(data))):
        raise LoadError(f"{relative}: {', '.join(written)} are member directories, not fields of the file")
    entity: Entity = context.validate(chosen, data, relative, origin)
    return entity


def place_element(
    context: LoadContext,
    entity: Entity,
    path: str,
    origin: str,
    parent: Entity | None,
    directory: str,
    relative: str,
) -> None:
    """Registers the declaration read from relative at path, held by parent, as the owner at origin declares it,
    binds its prose and loads the files it names and its member directories.
    """
    register(context, entity, path, origin, parent)
    bind_prose(context, entity, directory, relative)
    entity._file = relative
    _load_attachments(context, entity, directory, origin)
    for name, layout in type(entity).children.items():
        annotation = type(entity).model_fields[name].annotation
        if not layout.required and not context.exists(layout.listing_file(directory)):
            child: Collection[Any, Any] = Collection((), ())
            child.path, child.layout = entity.path, layout
        else:
            child = load_directory(context, layout, directory, member_type(annotation), entity.path, entity, origin)
        setattr(entity, name, child)


def _load_attachments(context: LoadContext, entity: Entity, directory: str, origin: str) -> None:
    """The declarations an owner names, each <file>.yaml beside the owner's file, at <owner path>/<their name>."""
    if not isinstance(entity, AttachmentOwnerMixin):
        return
    for attachment in entity.attachments():
        relative = f"{directory}/{attachment.file}.yaml"
        if not context.exists(relative):
            raise LoadError(f"{relative}: {entity.path} names {attachment.file}, which does not exist")
        attached = load_element(
            context, attachment.model, context.read(relative), relative, directory, entity.path, entity, origin
        )
        attachment.bind(attached)
