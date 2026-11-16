from __future__ import annotations

from collections.abc import Iterator
from typing import Any, TypeVar, get_args

from pydantic import GetCoreSchemaHandler
from pydantic_core import core_schema

from bedrock.key import Key

K = TypeVar("K", bound=Key)
E = TypeVar("E")


class Collection[K: Key, E]:
    """Members that each declare a key of kind K.

    A collection written as a map keeps each map key as the member's label.
    """

    __slots__ = ("_members", "_labels")

    def __init__(self, members: tuple[E, ...] = (), labels: tuple[str, ...] | None = None) -> None:
        self._members = members
        self._labels = labels

    def __iter__(self) -> Iterator[E]:
        return iter(self._members)

    def __len__(self) -> int:
        return len(self._members)

    def __getitem__(self, index: int) -> E:
        return self._members[index]

    def labelled(self) -> Iterator[tuple[str, E]]:
        if self._labels is None:
            raise TypeError("collection was not written as a map")
        return zip(self._labels, self._members, strict=False)

    def label(self, label: str) -> E | None:
        if self._labels is None:
            raise TypeError("collection was not written as a map")
        for own, member in zip(self._labels, self._members, strict=False):
            if own == label:
                return member
        return None

    @classmethod
    def __get_pydantic_core_schema__(cls, source: Any, handler: GetCoreSchemaHandler) -> core_schema.CoreSchema:
        _, member = get_args(source)
        member_schema = handler.generate_schema(member)

        def from_list(members: list[Any]) -> Collection[Any, Any]:
            return cls(tuple(members))

        def from_map(members: dict[str, Any]) -> Collection[Any, Any]:
            return cls(tuple(members.values()), tuple(members))

        return core_schema.union_schema(
            [
                core_schema.is_instance_schema(cls),
                core_schema.no_info_after_validator_function(from_list, core_schema.list_schema(member_schema)),
                core_schema.no_info_after_validator_function(
                    from_map, core_schema.dict_schema(core_schema.str_schema(), member_schema)
                ),
            ],
            mode="left_to_right",
        )
