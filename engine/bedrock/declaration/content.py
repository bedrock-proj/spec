"""The parsing of declaration contents: every content model rejects unknown keys and coerces nothing."""

from collections.abc import Iterator

from pydantic import BaseModel, ConfigDict

CONTENT_CONFIG = ConfigDict(extra="forbid", frozen=True, strict=True)


def iter_parts(value: object) -> Iterator[object]:
    """The parts one level below `value`: a model's field values, or the elements of a tuple or list."""
    if isinstance(value, BaseModel):
        for field_name in type(value).model_fields:
            yield getattr(value, field_name)
    elif isinstance(value, tuple | list):
        yield from value


def walk_content(value: object) -> Iterator[object]:
    """`value` and every part below it, each before its own parts."""
    yield value
    for part in iter_parts(value):
        yield from walk_content(part)
