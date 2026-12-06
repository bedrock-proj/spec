"""Merging an extension's declaration document into the base document, by the rules its content types give.

The first rule that fits the type applies:

1. A `MergeRule` in the `Annotated` metadata merges the two values.
2. A model takes the keys of both sides and merges a key on both sides by its field's type. A `RootModel` merges as
   its `root` field.
3. A list of named members matches the members by name, merges a matched pair and appends the rest.
   A `MemberMap` matches its entries by key.
4. A union merges as the type the base value validates as.
5. Any other value must be the same value of the same type on both sides.

The named members that the overlay brings in whole, by an appended member or by a key that only the overlay has, are
listed in `Merged.added` together with the named members inside them.
"""

import types
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Annotated, Protocol, TypeAliasType, Union, get_args, get_origin, runtime_checkable

from pydantic import BaseModel, RootModel, TypeAdapter
from pydantic.fields import FieldInfo

from bedrock.declaration.member import MemberMixin


@runtime_checkable
class MergeRule(Protocol):
    """Merges a value whose type carries it, in place of the rules for that type."""

    def merge(self, base: object, overlay: object) -> object: ...


@dataclass(frozen=True)
class Merged:
    document: object
    added: tuple[tuple[str, ...], ...]
    """The name chains, outermost first, of the named members the overlay added."""


@dataclass(frozen=True)
class _At:
    keys: tuple[str, ...] = ()
    names: tuple[str, ...] = ()
    added: list[tuple[str, ...]] = field(default_factory=list)

    def into_key(self, key: str) -> "_At":
        return _At((*self.keys, key), self.names, self.added)

    def into_member(self, name: str) -> "_At":
        return _At((*self.keys, name), (*self.names, name), self.added)

    def error(self, message: str) -> ValueError:
        return ValueError(f"{'.'.join(self.keys) or 'the document'}: {message}")


def merge_documents(content_type: type[BaseModel], base: object, overlay: object) -> Merged:
    """Lay the overlay document over the base document. Neither input changes."""
    at = _At()
    document = _merge(content_type, base, overlay, at)
    return Merged(document, tuple(at.added))


def _merge(annotation: object, base: object, overlay: object, at: _At) -> object:
    annotation, rule = _unwrap(annotation)
    if rule is not None:
        return _apply(rule, base, overlay, at)
    if isinstance(annotation, type) and issubclass(annotation, RootModel):
        return _merge_info(annotation.model_fields["root"], base, overlay, at)
    if isinstance(annotation, type) and issubclass(annotation, BaseModel):
        return _merge_model(annotation, base, overlay, at)
    element = _named_element(annotation)
    if element is not None:
        return _merge_named(element, base, overlay, at)
    if get_origin(annotation) in (Union, types.UnionType):
        return _merge_union(annotation, base, overlay, at)
    return _same(base, overlay, at)


def _unwrap(annotation: object, *, stop_at_rule: bool = True) -> tuple[object, MergeRule | None]:
    """Expand type aliases and strip `Annotated` down to the first `MergeRule` or the bare type. Without
    `stop_at_rule`, strip down to the bare type past any rule."""
    while True:
        origin = get_origin(annotation)
        if isinstance(annotation, TypeAliasType):
            annotation = annotation.__value__
        elif isinstance(origin, TypeAliasType):
            annotation = origin.__value__[get_args(annotation)]
        elif origin is Annotated:
            inner, *metadata = get_args(annotation)
            rule = _rule_in(metadata)
            if rule is not None and stop_at_rule:
                return annotation, rule
            annotation = inner
        else:
            return annotation, None


def _rule_in(metadata: Sequence[object]) -> MergeRule | None:
    return next((item for item in metadata if isinstance(item, MergeRule)), None)


def _apply(rule: MergeRule, base: object, overlay: object, at: _At) -> object:
    try:
        return rule.merge(base, overlay)
    except ValueError as error:
        raise at.error(str(error)) from error


def _merge_model(model: type[BaseModel], base: object, overlay: object, at: _At) -> dict[str, object]:
    base_keys, overlay_keys = _mapping(base, at), _mapping(overlay, at)
    merged = {**base_keys, **overlay_keys}
    for key, value in overlay_keys.items():
        info = _find_field(model, key)
        if info is None:
            raise at.into_key(key).error(f"{model.__name__} has no such key")
        if key in base_keys:
            merged[key] = _merge_info(info, base_keys[key], value, at.into_key(key))
        else:
            _record_added(info.annotation, value, at.into_key(key))
    return merged


def _find_field(model: type[BaseModel], key: str) -> FieldInfo | None:
    """The field of `model` that `key`, its name or its alias, writes."""
    return next((info for name, info in model.model_fields.items() if (info.alias or name) == key), None)


def _merge_info(info: FieldInfo, base: object, overlay: object, at: _At) -> object:
    rule = _rule_in(info.metadata)
    if rule is not None:
        return _apply(rule, base, overlay, at)
    return _merge(info.annotation, base, overlay, at)


def _named_element(annotation: object) -> object | None:
    """The element type of a list or tuple of named members, or None for any other type."""
    origin, args = get_origin(annotation), get_args(annotation)
    if not (origin is list or (origin is tuple and args[1:] == (Ellipsis,))):
        return None
    element: object = args[0]
    bare, _ = _unwrap(element)
    members = get_args(bare) if get_origin(bare) in (Union, types.UnionType) else (bare,)
    if all(isinstance(member, type) and issubclass(member, MemberMixin) for member in members):
        return element
    return None


def _merge_named(element: object, base: object, overlay: object, at: _At) -> object:
    if isinstance(base, list) and isinstance(overlay, list):
        return _merge_members(element, base, overlay, at)
    if isinstance(base, dict) and isinstance(overlay, dict):
        merged = _merge_members(element, _listed(base, at), _listed(overlay, at), at)
        return {_name_of(member, at): _without_name(member, at) for member in merged}
    raise at.error(f"the base has {base!r} and the overlay {overlay!r}, which are not both lists or both mappings")


def _listed(entries: dict[object, object], at: _At) -> list[object]:
    """The entries of a `MemberMap` as the members it reads them as, each with its key as its name."""
    return [_named_entry(key, value, at.into_member(str(key))) for key, value in entries.items()]


def _named_entry(key: object, value: object, at: _At) -> dict[str, object]:
    entry = _mapping(value, at)
    if "name" in entry:
        raise at.error("the key names its member, so the member may not have a name of its own")
    return {"name": key, **entry}


def _without_name(member: object, at: _At) -> dict[str, object]:
    return {key: value for key, value in _mapping(member, at).items() if key != "name"}


def _merge_members(element: object, base: list[object], overlay: list[object], at: _At) -> list[object]:
    base_named, overlay_named = _by_name(base, at), _by_name(overlay, at)
    merged = [
        _merge(element, member, overlay_named[name], at.into_member(name)) if name in overlay_named else member
        for name, member in base_named.items()
    ]
    for name, member in overlay_named.items():
        if name not in base_named:
            _record_added(element, member, at)
            merged.append(member)
    return merged


def _by_name(members: list[object], at: _At) -> dict[str, object]:
    named: dict[str, object] = {}
    for member in members:
        name = _name_of(member, at)
        if name in named:
            raise at.error(f"{name!r} names two members")
        named[name] = member
    return named


def _name_of(member: object, at: _At) -> str:
    name = _mapping(member, at).get("name")
    if not isinstance(name, str):
        raise at.error(f"the member {member!r} has no name")
    return name


def _merge_union(union: object, base: object, overlay: object, at: _At) -> object:
    try:
        arm = _choose_arm(union, base)
    except ValueError as error:
        raise at.error(f"the base value: {error}") from error
    return _merge(arm, base, overlay, at)


def _choose_arm(union: object, value: object) -> object:
    """The type of `union` that reads `value` as the union does. Raise `ValueError` if the union rejects `value`."""
    chosen = TypeAdapter[object](union).validate_python(value)
    arm = next((arm for arm in get_args(union) if _validates_as(arm, value, type(chosen))), None)
    if arm is None:
        raise ValueError(f"no type of {union} reads it as {type(chosen).__name__}")
    return arm


def _validates_as(arm: object, base: object, kind: type) -> bool:
    try:
        return type(TypeAdapter[object](arm).validate_python(base)) is kind
    except ValueError:
        return False


def _same(base: object, overlay: object, at: _At) -> object:
    if type(base) is not type(overlay) or base != overlay:
        raise at.error(f"the base has {base!r}, but the overlay has {overlay!r}")
    return base


def _mapping(value: object, at: _At) -> dict[str, object]:
    if not isinstance(value, dict):
        raise at.error(f"{value!r} is not a mapping")
    return value


def _record_added(annotation: object, value: object, at: _At) -> None:
    """Add to `at.added` each named member in `value`, which the overlay brings in whole, read as `annotation`.

    A part that `annotation` does not read is skipped: validating the merged document reports it."""
    bare, _ = _unwrap(annotation, stop_at_rule=False)
    origin, args = get_origin(bare), get_args(bare)
    if isinstance(bare, type) and issubclass(bare, RootModel):
        _record_added(bare.model_fields["root"].annotation, value, at)
    elif isinstance(bare, type) and issubclass(bare, BaseModel):
        _record_model(bare, value, at)
    elif origin in (Union, types.UnionType):
        try:
            arm = _choose_arm(bare, value)
        except ValueError:
            return
        _record_added(arm, value, at)
    elif _named_element(bare) is not None and isinstance(value, dict):
        for key, entry in value.items():
            if isinstance(entry, dict):
                _record_added(args[0], {**entry, "name": key}, at)
    elif origin in (list, tuple, set, frozenset) and isinstance(value, list | tuple):
        element_types = args if origin is tuple and args[1:] != (Ellipsis,) else (args[0],) * len(value)
        for element_type, element in zip(element_types, value, strict=False):
            _record_added(element_type, element, at)
    elif origin in (dict, Mapping) and isinstance(value, dict):
        for part in value.values():
            _record_added(args[1], part, at)


def _record_model(model: type[BaseModel], value: object, at: _At) -> None:
    if not isinstance(value, dict):
        return
    if issubclass(model, MemberMixin):
        name = value.get("name")
        if not isinstance(name, str):
            return
        at.added.append((*at.names, name))
        at = at.into_member(name)
    for key, part in value.items():
        info = _find_field(model, key)
        if info is not None:
            _record_added(info.annotation, part, at.into_key(key))
