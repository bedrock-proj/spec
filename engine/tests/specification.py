"""The directories of the specifications and the reading of their YAML files, as the tests of every engine use them.

Every engine root's `tests` directory is part of one `tests` namespace package, so a test anywhere imports this as
`tests.specification`.
"""

from collections import Counter
from collections.abc import Iterable
from copy import deepcopy
from pathlib import Path
from typing import cast

import pytest
from pydantic import ValidationError

import bedrock.declaration.main
from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.declaration.main import Declaration, load, read_yaml, validate

SPECIFICATION = Path(__file__).resolve().parents[2]
ISA = SPECIFICATION / "isa"
ELF = SPECIFICATION / "elf"
C_ABI = SPECIFICATION / "c/abi"


def read_mapping(path: Path) -> dict[str, object]:
    """The YAML file at `path`, whose root is a mapping, as plain data."""
    return cast(dict[str, object], read_yaml(path))


def files_read(
    monkeypatch: pytest.MonkeyPatch, declaration: type[DirectoryDeclaration], directory: Path
) -> Counter[Path]:
    """The files that loading `declaration` at `directory` reads, each with the number of times it is read."""
    read = bedrock.declaration.main.read_yaml
    paths: Counter[Path] = Counter()

    def recorded(path: Path) -> object:
        paths[path] += 1
        return read(path)

    monkeypatch.setattr(bedrock.declaration.main, "read_yaml", recorded)
    load(declaration, directory)
    return paths


def extension_files(directory: Path) -> Counter[Path]:
    """The YAML files that an extension's declaration reads at its directory `directory`: every one there outside its
    `engine/`, but its `extension.yaml`, which the base module's list of extensions reads."""
    engine = directory / "engine"
    return Counter(
        path
        for path in directory.rglob("*.yaml")
        if engine not in path.parents and path != directory / "extension.yaml"
    )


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


def at(data: object, path: Iterable[str | int]) -> object:
    """The value at `path` in `data`."""
    for step in path:
        data = (
            cast(dict[str, object], data)[cast(str, step)]
            if isinstance(data, dict)
            else cast(list[object], data)[cast(int, step)]
        )
    return data


def assert_rejects_a_repeated_name(
    declaration: type[Declaration], root: Path, file: str, path: tuple[str | int, ...]
) -> None:
    """Validating the file at `root / file` with the first item of the list collection at `path` written twice fails,
    once, at `path`."""
    data = read_yaml(root / file)
    items = cast(list[object], at(data, path))
    with pytest.raises(ValidationError) as caught:
        validate(declaration, replaced(data, path, [*items, items[0]]))
    # A layout is a union of a pattern and a reference, and pydantic puts the tag of the branch in the location.
    assert tuple(step for step in caught.value.errors()[0]["loc"] if step != "pattern") == path
