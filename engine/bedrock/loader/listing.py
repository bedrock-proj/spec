"""Listing files: a YAML list of directory names, in order."""

from __future__ import annotations

from pathlib import Path

from bedrock.errors import LoadError
from bedrock.loader.context import read_yaml
from bedrock.path import is_directory_name


def read_listing(root: Path, relative: str) -> list[str]:
    """The names that the listing file relative to root lists, in order. An empty listing lists none."""
    if not (root / relative).is_file():
        raise LoadError(f"{relative} does not exist")
    data = read_yaml(root, relative)
    if data is None:
        return []
    if not isinstance(data, list) or not all(isinstance(item, str) for item in data):
        raise LoadError(f"{relative}: not a list of directory names")
    seen: set[str] = set()
    for item in data:
        if not is_directory_name(item):
            raise LoadError(f"{relative}: {item!r} may use only lowercase letters, digits and underscores")
        if item in seen:
            raise LoadError(f"{relative}: {item!r} is listed twice")
        seen.add(item)
    return data
