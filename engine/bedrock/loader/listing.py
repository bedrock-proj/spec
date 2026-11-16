from __future__ import annotations

import re

from bedrock.errors import LoadError

MEMBER_NAME = re.compile(r"[a-z0-9_]+")


def read_listing(data: object, where: str) -> tuple[str, ...]:
    """A listing file: the member directory names, in collection order. An empty file lists no members."""
    if data is None:
        return ()
    if not isinstance(data, list) or not all(isinstance(item, str) for item in data):
        raise LoadError(f"{where}: not a list of member names")
    seen: set[str] = set()
    for item in data:
        if not MEMBER_NAME.fullmatch(item):
            raise LoadError(f"{where}: member name {item!r} may use only lowercase letters, digits and underscores")
        if item in seen:
            raise LoadError(f"{where}: member {item!r} is listed twice")
        seen.add(item)
    return tuple(data)
