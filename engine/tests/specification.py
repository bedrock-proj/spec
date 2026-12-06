"""The directories of the specifications and the reading of their YAML files, as the tests of every engine use them.

Every engine root's `tests` directory is part of one `tests` namespace package, so a test anywhere imports this as
`tests.specification`.
"""

from collections.abc import Iterable
from copy import deepcopy
from pathlib import Path
from typing import cast

from ruamel.yaml import YAML

SPECIFICATION = Path(__file__).resolve().parents[2]
ISA = SPECIFICATION / "isa"
ELF = SPECIFICATION / "elf"
C_ABI = SPECIFICATION / "c/abi"


def read_yaml(path: Path) -> object:
    """The YAML file at `path` as plain data, without a model."""
    return cast(object, YAML(typ="safe", pure=True).load(path))  # pyright: ignore[reportUnknownMemberType]


def read_mapping(path: Path) -> dict[str, object]:
    """The YAML file at `path`, whose root is a mapping, as plain data."""
    return cast(dict[str, object], read_yaml(path))


def item_files(paths: Iterable[Path]) -> list[Path]:
    """`paths` in order, without the list files: a list file names the items of a directory, and its root is a list."""
    return sorted(path for path in paths if not isinstance(read_yaml(path), list))


def replaced(data: object, path: tuple[str | int, ...], value: object) -> object:
    """A deep copy of `data` with `value` at `path`."""
    copy = deepcopy(data)
    *parents, last = path
    container = cast(dict[str, object] | list[object], at(copy, parents))
    if isinstance(container, dict):
        container[cast(str, last)] = value
    else:
        container[cast(int, last)] = value
    return copy


def removed(data: object, path: tuple[str | int, ...]) -> object:
    """A deep copy of `data` without the key or item at `path`."""
    copy = deepcopy(data)
    *parents, last = path
    container = cast(dict[str, object] | list[object], at(copy, parents))
    if isinstance(container, dict):
        del container[cast(str, last)]
    else:
        del container[cast(int, last)]
    return copy


def at(data: object, path: Iterable[str | int]) -> object:
    """The value at `path` in `data`."""
    for step in path:
        data = (
            cast(dict[str, object], data)[cast(str, step)]
            if isinstance(data, dict)
            else cast(list[object], data)[cast(int, step)]
        )
    return data
