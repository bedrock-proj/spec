"""The parsing of declaration contents: every content model rejects unknown keys and coerces nothing."""

from collections.abc import Iterator, Mapping
from typing import Annotated

from pydantic import BaseModel, BeforeValidator, ConfigDict

CONTENT_CONFIG = ConfigDict(extra="forbid", frozen=True, strict=True)


def _list_to_tuple(raw: object) -> object:
    return tuple(raw) if isinstance(raw, list) else raw


type Items[T] = Annotated[tuple[T, ...], BeforeValidator(_list_to_tuple)]
"""A YAML sequence read as a tuple, so that a frozen content model holds no list. Each element still validates
strictly."""


def iter_parts(value: object) -> Iterator[object]:
    """The parts one level below `value`: a model's field values, a mapping's values, or the elements of a tuple,
    list or set."""
    if isinstance(value, BaseModel):
        for field_name in type(value).model_fields:
            yield getattr(value, field_name)
    elif isinstance(value, Mapping):
        yield from value.values()
    elif isinstance(value, tuple | list | set | frozenset):
        yield from value


def walk_content(value: object) -> Iterator[object]:
    """`value` and every part below it, each before its own parts."""
    yield value
    for part in iter_parts(value):
        yield from walk_content(part)
