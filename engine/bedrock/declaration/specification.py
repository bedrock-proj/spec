"""Abstract Spec container and common YAML loading, Mixin composition, ordering, and resolution."""

from __future__ import annotations

from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from dataclasses import fields as dataclass_fields
from dataclasses import is_dataclass
from graphlib import CycleError, TopologicalSorter
from pathlib import Path as FsPath
from typing import Any, Self

from pydantic import BaseModel, ValidationError, create_model

from bedrock.declaration.array import expand_array
from bedrock.declaration.augment import Augment, is_augment, parse_augment
from bedrock.declaration.collection import Collection
from bedrock.declaration.entity import Entity
from bedrock.declaration.error import LoadError
from bedrock.declaration.key import KeySpace
from bedrock.declaration.kind import Kind
from bedrock.declaration.path import Path
from bedrock.declaration.prose import resolve_prose
from bedrock.declaration.reference import Ref
from bedrock.declaration.source import read_yaml, validation_error


class Spec:
    """Abstract top-level loaded specification owning registered entities and collections (D3)."""

    def __new__(cls, *args: object, **kwargs: object) -> Self:
        if cls is Spec:
            raise TypeError("Spec is abstract and must be subclassed")
        return super().__new__(cls)

    def __init__(self, root: FsPath, root_path: Path) -> None:
        self.root = root
        self.root_path = root_path
        self.entities: dict[Path, Entity] = {}
        self.collections: dict[Path, Collection[Any, Any]] = {}

    def register(self, entity: Entity) -> None:
        """Register an entity under its bound path, rejecting duplicates."""
        if entity.path in self.entities:
            raise LoadError(
                f"duplicate declaration path {entity.path}",
                path=str(entity.path),
                file=entity.source_file,
            )
        self.entities[entity.path] = entity

    def register_collection(self, collection: Collection[Any, Any]) -> None:
        """Register a loaded collection under its path."""
        self.collections[collection.path] = collection

    def get(self, path: Path) -> Entity | None:
        return self.entities.get(path)

    def require[E: Entity](self, path: Path, kind: type[E]) -> E:
        """Return entity at path verified to be an instance of kind, or raise LoadError."""
        found = self.entities.get(path)
        if not isinstance(found, kind):
            what = type(found).__name__ if found is not None else "nothing"
            raise LoadError(f"expected {kind.__name__} at {path}, found {what}", path=str(path))
        return found

    def all[E: Entity](self, kind: type[E]) -> tuple[E, ...]:
        """Return all registered entities matching kind in registration order."""
        return tuple(entity for entity in self.entities.values() if isinstance(entity, kind))

    def one[E: Entity](self, kind: type[E]) -> E:
        """Return the unique registered entity of kind, raising LoadError otherwise."""
        found = self.all(kind)
        if len(found) != 1:
            raise LoadError(f"expected one {kind.__name__}, found {len(found)}")
        return found[0]


def read_listing(root: FsPath, relative: str) -> tuple[str, ...]:
    """Read a YAML `<noun>.yaml` listing file into validated unique directory names."""
    data = read_yaml(root, relative)
    if data is None:
        return ()
    if not isinstance(data, list):
        raise LoadError("listing file must be a YAML sequence", file=relative)
    seen: set[str] = set()
    members: list[str] = []
    for item in data:
        if not isinstance(item, str) or not item or "/" in item or "\\" in item or item in {".", ".."}:
            raise LoadError(f"invalid collection member entry {item!r}", file=relative)
        if item in seen:
            raise LoadError(f"duplicate member {item!r} in listing", file=relative)
        seen.add(item)
        members.append(item)
    return tuple(members)


def compose_model[E: Entity](base: type[E], mixins: Sequence[type[BaseModel]]) -> type[E]:
    """Compose a per-unit Entity subclass carrying extension Mixin fields (D4, D16)."""
    if not mixins:
        return base
    bases: tuple[type[Any], ...] = (base, *mixins)
    composed: Any = create_model(base.__name__, __base__=bases, __module__=base.__module__)
    assert isinstance(composed, type) and issubclass(composed, base)
    return composed


def topological_order[T](dependencies: Mapping[T, Iterable[T]]) -> tuple[T, ...]:
    """Order nodes with dependencies before dependents using stdlib TopologicalSorter (D16)."""
    sorter: TopologicalSorter[T] = TopologicalSorter(dependencies)
    try:
        return tuple(sorter.static_order())
    except CycleError as error:
        cycle = error.args[1] if len(error.args) > 1 else error.args
        raise LoadError(f"dependency cycle: {cycle}") from None


def _validate_and_place[E: Entity](
    spec: Spec,
    model_cls: type[E],
    data: dict[str, Any],
    relative: str,
    member_dir: FsPath,
    collection_path: Path,
    owner_path: Path,
) -> E:
    try:
        entity = model_cls.model_validate(data)
    except ValidationError as error:
        raise validation_error(error, data, relative) from None

    target_path = collection_path.child(entity.identity)
    prose_refs = resolve_prose(entity.prose, member_dir, relative, str(target_path))
    entity.bind_location(target_path, relative, owner_path, prose_refs)
    spec.register(entity)
    return entity


def load_file[E: Entity](
    spec: Spec,
    kind: Kind[E],
    directory: str,
    owner_path: Path,
    *,
    model: type[E] | None = None,
    augments: list[Augment] | None = None,
) -> E | None:
    """Load one fixed declaration file (`<directory>/<kind.file>`) if present."""
    assert not kind.is_collection
    relative = kind.fixed_file(directory)
    target = spec.root / relative
    if not target.is_file():
        if kind.required:
            raise LoadError(f"missing required declaration file {relative}", path=str(owner_path), file=relative)
        return None

    data = read_yaml(spec.root, relative)
    if data is None:
        data = {}
    if not isinstance(data, dict):
        raise LoadError("declaration file must contain a YAML mapping", file=relative)
    if is_augment(data):
        if augments is None:
            raise LoadError("augments is not supported for this fixed declaration", file=relative)
        augments.append(parse_augment(data, relative, target.parent, owner_path))
        return None

    parent_path = owner_path.child(kind.path_segment) if kind.path_segment else owner_path
    return _validate_and_place(
        spec,
        model or kind.model,
        data,
        relative,
        target.parent,
        parent_path,
        owner_path,
    )


def load_directory[E: Entity](
    spec: Spec,
    kind: Kind[E],
    directory: str,
    owner_path: Path,
    *,
    model: type[E] | None = None,
    augments: list[Augment] | None = None,
    key_space: KeySpace[Any] | None = None,
) -> Collection[Any, E]:
    """Load a directory collection (`<directory>/<plural>/<noun>.yaml`), expanding `array:` and capturing augments."""
    assert kind.is_collection
    model_cls = model or kind.model
    segment = kind.collection_segment()
    coll_path = owner_path.child(segment) if segment else owner_path
    collection: Collection[Any, E] = Collection(coll_path, model_cls, key_space=key_space)
    listing_rel = kind.listing_file(directory)
    listing_file = spec.root / listing_rel

    if not listing_file.is_file():
        if kind.required:
            raise LoadError(f"missing required collection listing {listing_rel}", path=str(coll_path), file=listing_rel)
        spec.register_collection(collection)
        return collection

    for member in read_listing(spec.root, listing_rel):
        member_dir_rel, member_file_rel = kind.member_file(directory, member)
        member_file = spec.root / member_file_rel
        if not member_file.is_file():
            raise LoadError(
                f"listed member file {member_file_rel} does not exist",
                path=str(coll_path),
                file=listing_rel,
            )
        raw = read_yaml(spec.root, member_file_rel)
        for item in expand_array(raw, member_file_rel):
            if is_augment(item):
                if augments is None:
                    raise LoadError("augments is not allowed here", file=member_file_rel)
                augments.append(parse_augment(item, member_file_rel, member_file.parent, owner_path))
                continue
            entity = _validate_and_place(
                spec,
                model_cls,
                item,
                member_file_rel,
                member_file.parent,
                coll_path,
                owner_path,
            )
            collection.add(entity, kind.key_of(entity))

    spec.register_collection(collection)
    return collection


def iter_refs(obj: Any) -> Iterator[Ref[Any]]:
    """Yield every Ref instance reachable inside nested models, collections, dataclasses, and containers."""
    seen: set[int] = set()
    stack: list[Any] = [obj]
    while stack:
        current = stack.pop()
        if current is None or isinstance(current, (str, bytes, int, float, bool)):
            continue
        obj_id = id(current)
        if obj_id in seen:
            continue
        seen.add(obj_id)

        if isinstance(current, Ref):
            yield current
        elif isinstance(current, Collection):
            stack.extend(current.elements)
        elif isinstance(current, BaseModel):
            for field_name in type(current).model_fields:
                stack.append(getattr(current, field_name))
        elif is_dataclass(current) and not isinstance(current, type):
            for dc_field in dataclass_fields(current):
                stack.append(getattr(current, dc_field.name))
        elif isinstance(current, Mapping):
            stack.extend(current.keys())
            stack.extend(current.values())
        elif isinstance(current, (list, tuple, set, frozenset)):
            stack.extend(current)


def resolve_references(
    spec: Spec,
    *,
    visible: Callable[[Path], set[Path]] | None = None,
) -> None:
    """Resolve every Ref on every entity in spec, enforcing optional owner visibility rules."""
    for entity in spec.entities.values():
        allowed_owners = visible(entity.owner_path) if visible is not None else None
        for ref in iter_refs(entity):
            if ref.resolved:
                continue
            target = spec.get(ref.path)
            if target is None:
                raise LoadError(
                    f"unresolved reference {ref.path}",
                    path=str(entity.path),
                    file=entity.source_file,
                )
            if allowed_owners is not None and target.owner_path not in allowed_owners:
                raise LoadError(
                    f"reference {ref.path} belongs to {target.owner_path}, not visible from {entity.owner_path}",
                    path=str(entity.path),
                    file=entity.source_file,
                )
            ref.resolve(target)
