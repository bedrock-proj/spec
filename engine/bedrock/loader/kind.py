"""Declaration kinds and how their elements are loaded: element files, member directories and additions."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import PurePosixPath
from typing import Any, Protocol, get_args

from pydantic import TypeAdapter, ValidationError

from bedrock.attachment import AttachmentOwnerMixin
from bedrock.bit_field import BitField
from bedrock.bits import BitPattern
from bedrock.collection import Collection
from bedrock.collection.array import expand_member
from bedrock.collection.layout import IN_FILE
from bedrock.collection.layout.directory import DirectoryLayout
from bedrock.entity import Entity
from bedrock.errors import LoadError
from bedrock.layout import LayoutMixin
from bedrock.loader.context import LoadContext, Validation
from bedrock.loader.registration import register
from bedrock.value_table import ValueTable
from bedrock.value_table.owner import ValueTableOwnerMixin


class Owner(Protocol):
    """What declarations are loaded under: its path and the directory of its files."""

    @property
    def path(self) -> str: ...

    @property
    def root(self) -> str: ...


class Kind[O: Owner, C](ABC):
    """One declaration kind: what an owner has of it and the checks that need resolved references."""

    name: str

    @abstractmethod
    def load(self, context: LoadContext, owner: O) -> C | None:
        """None when the owner has no declaration of this kind."""

    def check(self, context: LoadContext, owner: O, content: C) -> None:  # noqa: B027
        """Checks that need resolved references."""


class DeclarationKind[O: Owner, E: Entity](Kind[O, E]):
    """One named declaration an owner has at most once, in file. Its path is <owner path>/<declared name>, or
    <owner path>/<concept>/<declared name> when it belongs to a concept of the owner (event/frame.yaml). The file can
    add to another owner's declaration instead (augments: <path>); the owner then has none of its own.
    """

    def __init__(self, name: str, file: str, element: type[E], concept: str | None = None) -> None:
        self.name = name
        self.file = file
        self.element = element
        self.concept = concept

    def load(self, context: LoadContext, owner: O) -> E | None:
        relative = f"{owner.root}/{self.file}"
        if not context.exists(relative):
            return None
        directory = str(PurePosixPath(relative).parent)
        parent = f"{owner.path}/{self.concept}" if self.concept else owner.path
        element = load_element(context, self.element, context.read(relative), relative, directory, parent, owner)
        if isinstance(element, Addition):
            context.additions.append(element)
            return None
        return element


class CollectionKind[O: Owner, E: Entity](Kind[O, Collection[Any, E]]):
    """A collection of an owner, in member directories. Its path is <owner path>/<name>.

    annotation is the collection type Collection[K, E]; it names the members' keys.
    """

    def __init__(self, name: str, layout: DirectoryLayout, annotation: Any) -> None:
        self.name = name
        self.layout = layout
        self.annotation = annotation

    def load(self, context: LoadContext, owner: O) -> Collection[Any, E] | None:
        if not context.exists(self.layout.listing_file(owner.root)):
            return None
        return load_directory(
            context, self.layout, owner.root, member_type(self.annotation), f"{owner.path}/{self.name}", owner
        )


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
    context: LoadContext, layout: DirectoryLayout, directory: str, element: Any, path: str, parent: Any
) -> Collection[Any, Any]:
    """The members of a member-directory collection whose path is path. Additions wait in context.additions."""
    collection: Collection[Any, Any] = Collection((), ())
    collection.path = path
    collection.layout = layout
    for member_directory, relative in layout.members(context, directory):
        for data in expand_member(context.read(relative), relative):
            member = load_element(context, element, data, relative, member_directory, path, parent)
            if isinstance(member, Addition):
                context.additions.append(member)
            else:
                collection.add(member, member.identity)
    return collection


def _origin(context: LoadContext, parent: Any) -> str:
    """The owner a member belongs to: its parent's owner, or the parent itself when it is not a registered entity."""
    return context.registry.origin(parent.path) if isinstance(parent, Entity) else parent.path


def load_element(
    context: LoadContext,
    element: Any,
    data: Any,
    relative: str,
    directory: str,
    collection: str,
    parent: Any,
) -> Entity | Addition:
    """Validates one element file, registers it at <collection>/<name> and loads its member directories.

    element.select may pick a subtype from the data and the parent. A child collection is a field the element type
    lists in children; its members are in member directories, not in the element file.
    """
    origin = _origin(context, parent)
    if isinstance(data, dict) and "augments" in data:
        if not isinstance(data["augments"], str):
            raise LoadError(f"{relative}: augments names the path of the declaration it adds to")
        return Addition(data["augments"], data, relative, directory, origin, element)
    chosen = element.select(data, parent, context, origin, relative) if hasattr(element, "select") else element
    children: dict[str, DirectoryLayout] = getattr(chosen, "children", {})
    if isinstance(data, dict) and (written := sorted(set(children) & set(data))):
        raise LoadError(f"{relative}: {', '.join(written)} are member directories, not fields of the file")
    entity = context.validate(chosen, data, relative, origin)
    register(context, entity, f"{collection}/{entity.identity}", origin)
    bind_prose(context, entity, directory, relative)
    entity._file = relative
    _load_attachments(context, entity, directory)
    for name, layout in children.items():
        annotation = type(entity).model_fields[name].annotation
        if not layout.required and not context.exists(layout.listing_file(directory)):
            child: Collection[Any, Any] = Collection((), ())
            child.path, child.layout = entity.path, layout
        else:
            child = load_directory(context, layout, directory, member_type(annotation), entity.path, entity)
        setattr(entity, name, child)
    return entity


def bind_prose(context: LoadContext, entity: Entity, directory: str, relative: str) -> None:
    """The files each prose field names, each <name>.tex beside the declaration's own file."""
    names = [name for field in entity.prose_fields for name in getattr(entity, field)]
    if len(set(names)) != len(names):
        raise LoadError(f"{relative}: prose names a file twice")
    for field in entity.prose_fields:
        files = tuple(f"{directory}/{name}.tex" for name in getattr(entity, field))
        for file in files:
            if not context.exists(file):
                raise LoadError(f"{relative}: {field} names {PurePosixPath(file).stem}, but {file} does not exist")
        entity._prose_files[field] = files


def check_prose(context: LoadContext) -> None:
    """Only a declaration with a file of its own has prose; an element inside a file has a description only."""
    for entity in context.registry:
        if any(getattr(entity, field) and not entity.prose_files_of(field) for field in entity.prose_fields):
            raise LoadError(f"{entity.path}: only a declaration with a file of its own has prose")


def _load_attachments(context: LoadContext, entity: Entity, directory: str) -> None:
    """The declarations an owner names, each <file>.yaml beside the owner's file, at <owner path>/<their name>."""
    if not isinstance(entity, AttachmentOwnerMixin):
        return
    for attachment in entity.attachments():
        relative = f"{directory}/{attachment.file}.yaml"
        if not context.exists(relative):
            raise LoadError(f"{relative}: {entity.path} names {attachment.file}, which does not exist")
        attached = load_element(
            context, attachment.model, context.read(relative), relative, directory, entity.path, entity
        )
        attachment.bind(attached)


def check_value_tables(context: LoadContext) -> None:
    """A field's values is a table its own declaration lists, with rows whose values fit the field. Needs resolved
    references.
    """
    checked: set[int] = set()
    for entity in context.registry:
        if isinstance(entity, ValueTableOwnerMixin):
            for layout in _layouts(entity):
                if layout.layout is None:
                    continue
                for letter, field in layout.fields.labelled():
                    if field.values is not None:
                        _check_values(field, field.values.get(), entity.tables, layout.layout.run(letter).width)
                        checked.add(id(field))
    for entity in context.registry:
        if isinstance(entity, BitField) and entity.values is not None and id(entity) not in checked:
            raise LoadError(f"{entity.path}: {entity.values.path} is not a value table its declaration lists")


def _check_values(field: BitField, table: ValueTable[Any], tables: list[Any], width: int) -> None:
    if not any(table is own for own in tables):
        raise LoadError(f"{field.path}: {table.path} is not a value table its declaration lists")
    table.check()
    for row in table.rows:
        if row.value >= 1 << width:
            raise LoadError(f"{row.path}: value {row.value} does not fit {field.path} ({width} bits)")


def _layouts(model: Any) -> list[LayoutMixin[Any]]:
    """The model if it has a layout, and the layouts among its in-file members."""
    found = [model] if isinstance(model, LayoutMixin) else []
    for name in type(model).model_fields:
        value = getattr(model, name)
        if isinstance(value, Collection) and value.layout is IN_FILE:
            for member in value:
                if isinstance(member, Entity):
                    found.extend(_layouts(member))
    return found


def apply_additions(context: LoadContext) -> None:
    """Adds the members of each waiting addition to the collections of the same fields of its target."""
    pending, context.additions = context.additions, []
    for addition in pending:
        target = context.registry.get(addition.target)
        declaration = context.registry.get(addition.target.split("#", 1)[0])
        if target is None or not isinstance(declaration, addition.element):
            found = type(declaration).__name__ if target is not None else "nothing"
            raise LoadError(
                f"{addition.relative}: augments {addition.target}, {found}, not {addition.element.__name__}"
            )
        owner = context.registry.origin(target.path)
        if owner not in context.visible(addition.origin):
            unit, other = context.registry.get(addition.origin), context.registry.get(owner)
            raise LoadError(
                f"{addition.relative}: {addition.target} belongs to {other.name if other else owner}, "
                f"which {unit.name if unit else addition.origin} does not depend on"
            )
        _add(context, addition, target)


def _add(context: LoadContext, addition: Addition, target: Entity) -> None:
    children: dict[str, DirectoryLayout] = getattr(type(target), "children", {})
    fields = type(target).model_fields
    written = {key for key in addition.data if key not in ("name", "augments", "layout")}
    collections = {name for name in fields if _is_collection(fields[name].annotation)} - set(children)
    if "name" not in addition.data or written - collections:
        raise LoadError(f"{addition.relative}: an addition has name, augments, a layout and member collections only")
    if "layout" in addition.data:
        _add_layout(addition, target)
    for name, layout in children.items():
        if not context.exists(layout.listing_file(addition.directory)):
            continue
        source = load_directory(
            context, layout, addition.directory, member_type(fields[name].annotation), target.path, _At(addition)
        )
        for member in source:
            getattr(target, name).add(member, member.identity)
    for name in sorted(written):
        try:
            members: Collection[Any, Any] = TypeAdapter(fields[name].annotation).validate_python(
                addition.data[name], context=Validation(context, addition.origin)
            )
        except ValidationError as error:
            raise LoadError(f"{addition.relative}: {error}") from None
        collection = getattr(target, name)
        for label, member in zip(members.labels(), members, strict=True):
            collection.add(member, label)
            if isinstance(member, Entity):
                register(context, member, collection.member_path(member.identity), addition.origin)
            else:
                context.added[id(member)] = addition.origin


def _add_layout(addition: Addition, target: Entity) -> None:
    """The letters of the addition's layout take reserved bits of the target's own layout. Its other bits are _."""
    if not isinstance(target, LayoutMixin) or target.layout is None:
        raise LoadError(f"{addition.relative}: {target.path} has no layout of its own to add fields to")
    try:
        added = BitPattern.parse(addition.data["layout"])
    except ValueError as error:
        raise LoadError(f"{addition.relative}: {error}") from None
    layout = target.layout
    if added.width != layout.width or added.fixed_mask:
        raise LoadError(f"{addition.relative}: the layout is {layout.width} bits of field letters and _")
    bits = list(layout.text)
    for run in added.runs:
        if run.letter in layout.letters:
            raise LoadError(f"{addition.relative}: {target.path} already has the field letter {run.letter}")
        if layout.reserved_mask & run.mask != run.mask:
            raise LoadError(f"{addition.relative}: bits {run.msb}..{run.lsb} of {target.path} are not reserved")
        for position in range(run.lsb, run.msb + 1):
            bits[layout.width - 1 - position] = run.letter
    target.layout = BitPattern.parse("".join(bits))


@dataclass
class _At:
    """The parent of members an addition loads: they register under the target but belong to the adding owner."""

    addition: Addition

    @property
    def path(self) -> str:
        return self.addition.origin


def _is_collection(annotation: Any) -> bool:
    return getattr(annotation, "__origin__", None) is Collection or annotation is Collection
