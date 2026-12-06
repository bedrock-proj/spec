"""The directories of the specifications and the reading of their YAML files, as the tests of every engine use them.

Every engine root's `tests` directory is part of one `tests` namespace package, so a test anywhere imports this as
`tests.specification`.
"""

from collections.abc import Iterable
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
