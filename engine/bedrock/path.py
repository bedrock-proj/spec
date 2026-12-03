"""Declaration paths and the names they are made of.

A declaration with a file of its own has the path of what holds it, / and its identifier. An element written inside
that file adds # and its identifier, and an element one level further in adds . and its identifier. An identifier is a
name a path can hold; a directory name (a member directory a listing names, an attached file) is an identifier in
lowercase.
"""

from __future__ import annotations

import re
from typing import Annotated

from pydantic import PlainValidator

_IDENTIFIER = re.compile(r"[A-Za-z0-9_]+")
_DIRECTORY_NAME = re.compile(r"[a-z0-9_]+")
_PATH = re.compile(r"[a-z0-9_]+(?:/[A-Za-z0-9_]+)+(?:#[A-Za-z0-9_]+(?:\.[A-Za-z0-9_]+)*)?")

_DECLARATION = "/"
_IN_FILE = "#"
_NESTED = "."


def is_identifier(text: str) -> bool:
    return _IDENTIFIER.fullmatch(text) is not None


def _identifier(value: object) -> str:
    if not isinstance(value, str) or not is_identifier(value):
        raise ValueError(f"{value!r} is not an identifier: letters, digits and underscores")
    return value


# A declaration field that holds an identifier.
Identifier = Annotated[str, PlainValidator(_identifier)]


def is_directory_name(text: str) -> bool:
    return _DIRECTORY_NAME.fullmatch(text) is not None


def is_path(text: str) -> bool:
    return _PATH.fullmatch(text) is not None


def child_path(path: str, identity: str) -> str:
    """A declaration with a file of its own, held by the declaration or owner at path."""
    return f"{path}{_DECLARATION}{identity}"


def element_path(path: str, identity: str) -> str:
    """An element written inside the file of the declaration at path, or inside the element at path."""
    return f"{path}{_NESTED if _IN_FILE in path else _IN_FILE}{identity}"


def declaration_path(path: str) -> str:
    """The declaration whose file holds the element at path; path itself for a declaration with a file of its own."""
    return path.split(_IN_FILE, 1)[0]


def parent_path(path: str) -> str | None:
    """What holds the declaration or element at path; None for an owner, which nothing holds."""
    if _IN_FILE in path:
        declaration, inside = path.split(_IN_FILE, 1)
        return f"{declaration}{_IN_FILE}{inside.rsplit(_NESTED, 1)[0]}" if _NESTED in inside else declaration
    if _DECLARATION in path:
        return path.rsplit(_DECLARATION, 1)[0]
    return None


def last_name(path: str) -> str:
    """The identifier that path ends with."""
    return re.split(r"[/#.]", path)[-1]


def is_within(path: str, ancestor: str) -> bool:
    """path is held by ancestor, directly or through others."""
    return path.startswith((ancestor + _DECLARATION, ancestor + _IN_FILE, ancestor + _NESTED))
