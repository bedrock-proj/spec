"""MemberMap: a YAML object whose keys name its members. Each key becomes the `name` of its value."""

from typing import Annotated

from pydantic import BeforeValidator


def _put_keys_into_values(raw: object) -> object:
    if not isinstance(raw, dict):
        return raw
    return tuple(_put_key_into_value(key, value) for key, value in raw.items())


def _put_key_into_value(key: object, value: object) -> object:
    if not isinstance(value, dict):
        return value
    if "name" in value:
        raise ValueError(f"the key {key!r} names its member, so the member may not have a name of its own")
    return {"name": key, **value}


type MemberMap[M] = Annotated[tuple[M, ...], BeforeValidator(_put_keys_into_values)]
