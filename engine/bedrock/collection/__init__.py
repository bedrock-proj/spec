from __future__ import annotations

import types
from collections.abc import Iterator
from dataclasses import dataclass
from typing import Any, Literal, Union, get_args, get_origin

from pydantic import BaseModel, GetCoreSchemaHandler
from pydantic_core import core_schema

from bedrock.collection.layout import IN_FILE, CollectionLayout
from bedrock.key import Key
from bedrock.key.keys import Keys
from bedrock.key.scope import CollectionScope, KeyScope
from bedrock.schema_extension import ExtendingValidation


class NamedByKeyMixin:
    """A member that a collection written as a map names by its map key (sizes, size sets, opcode spaces)."""

    @classmethod
    def keyed(cls, key: str, body: Any) -> Any:
        """The data of the member written under map key key."""
        raise NotImplementedError


class Collection[K: Key[Any], E]:
    """Members of type E that each declare a key of kind K. The order is the declaration order. E may be a union of
    member types; each member is the one whose fields its data has.

    path is the collection's path: a member's path is the path, a separator and its name (layout decides which).
    A collection written as a map keeps each map key as the member's label.
    """

    __slots__ = ("_members", "_labels", "path", "layout")

    def __init__(self, members: tuple[E, ...] = (), labels: tuple[str, ...] | None = None) -> None:
        self._members = list(members)
        self._labels = list(labels) if labels is not None else None
        self.path: str | None = None
        self.layout: CollectionLayout = IN_FILE

    def __iter__(self) -> Iterator[E]:
        return iter(self._members)

    def __len__(self) -> int:
        return len(self._members)

    def __getitem__(self, index: int) -> E:
        return self._members[index]

    def labelled(self) -> Iterator[tuple[str, E]]:
        if self._labels is None:
            raise TypeError("collection was not written as a map")
        return zip(self._labels, self._members, strict=True)

    def label(self, label: str) -> E | None:
        if self._labels is None:
            raise TypeError("collection was not written as a map")
        return next((member for own, member in zip(self._labels, self._members, strict=True) if own == label), None)

    def labels(self) -> list[str | None]:
        return list(self._labels) if self._labels is not None else [None] * len(self._members)

    def add(self, member: E, label: str | None = None) -> None:
        """A member that follows the members already there. A collection written as a map needs its label."""
        self._members.append(member)
        if self._labels is not None:
            if label is None:
                raise TypeError("a member of a labelled collection needs its label")
            self._labels.append(label)

    def member_path(self, name: str) -> str:
        if self.path is None:
            raise RuntimeError("collection has no path yet")
        return self.layout.member_path(self.path, name)

    @classmethod
    def __get_pydantic_core_schema__(cls, source: Any, handler: GetCoreSchemaHandler) -> core_schema.CoreSchema:
        _, member = get_args(source)
        member_schema = handler.generate_schema(member)
        if isinstance(member, type) and issubclass(member, BaseModel):
            model: type[BaseModel] = member

            def extended(value: Any, inner: Any, info: core_schema.ValidationInfo) -> Any:
                # A member takes the fields that the owners visible to the loading owner add (SchemaExtension).
                context = info.context
                if isinstance(value, dict) and isinstance(context, ExtendingValidation):
                    chosen = context.extended(model)
                    if chosen is not model:
                        return chosen.model_validate(value, context=context)
                return inner(value)

            member_schema = core_schema.with_info_wrap_validator_function(extended, member_schema)

        def from_list(members: list[Any]) -> Collection[Any, Any]:
            return cls(tuple(members))

        def from_map(members: dict[str, Any]) -> Collection[Any, Any]:
            return cls(tuple(members.values()), tuple(members))

        choices = get_args(member) if get_origin(member) in (Union, types.UnionType) else (member,)
        # The members take their name from the map key when every member type does, in the same way.
        named = [choice for choice in choices if isinstance(choice, type) and issubclass(choice, NamedByKeyMixin)]
        alike = len(named) == len(choices) and len({choice.keyed.__func__ for choice in named}) == 1
        key_of = named[0].keyed if alike else None

        def name_by_key(members: Any) -> Any:
            if key_of is None or not isinstance(members, dict):
                return members
            return {key: key_of(key, body) for key, body in members.items()}

        map_schema = core_schema.no_info_after_validator_function(
            from_map, core_schema.dict_schema(core_schema.str_schema(), member_schema)
        )
        return core_schema.union_schema(
            [
                core_schema.is_instance_schema(cls),
                core_schema.no_info_after_validator_function(from_list, core_schema.list_schema(member_schema)),
                core_schema.no_info_before_validator_function(name_by_key, map_schema),
            ],
            mode="left_to_right",
        )


@dataclass(frozen=True)
class KeySpec:
    """One key a collection's members declare, read from the collection type Collection[K, E]."""

    key: type[Key[Any]]
    scope: type[KeyScope]
    width: int | None

    @classmethod
    def parse(cls, annotation: Any) -> list[KeySpec]:
        """The key specs of Collection[K, E], or of K itself."""
        if get_origin(annotation) is Collection:
            annotation = get_args(annotation)[0]
        origin = get_origin(annotation) or annotation
        arguments = get_args(annotation)
        if origin is Keys:
            return [spec for argument in arguments for spec in cls.parse(argument)]
        width = next(
            (get_args(argument)[0] for argument in arguments if get_origin(argument) is Literal),
            None,
        )
        scope = next(
            (argument for argument in arguments if isinstance(argument, type) and issubclass(argument, KeyScope)),
            CollectionScope,
        )
        return [cls(origin, scope, width)]
