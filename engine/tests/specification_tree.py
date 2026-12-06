from collections import Counter
from collections.abc import Iterator, Mapping
from pathlib import Path
from typing import cast

import pytest
from pydantic import BaseModel

import bedrock.c_abi.declaration.specification
import bedrock.cfi.declaration.module
import bedrock.elf.declaration.specification
import bedrock.fp.declaration.module
import bedrock.fptransa.declaration.module
import bedrock.isa.declaration.module.extension
import bedrock.isa.declaration.module.main
import bedrock.vector.declaration.module
import bedrock.vectorfp.declaration.module
from bedrock.declaration.child import Child
from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.declaration.item_collection import GenericItemCollectionDeclaration
from bedrock.declaration.main import load, read_yaml
from bedrock.declaration.reference import SpecificationReferenceDeclaration
from bedrock.declaration.tagged_reference import TaggedSpecificationReference
from tests.specification import C_ABI, ELF, ISA, files_read

EXTENSIONS = ISA / "extensions"

# Where reading starts: the base module, what each extension adds in its directory, the ELF ABI and the C ABI.
STARTING_POINTS: list[tuple[type[DirectoryDeclaration], Path]] = [
    (bedrock.isa.declaration.module.main.ModuleDeclaration, ISA),
    (bedrock.cfi.declaration.module.ModuleDeclaration, EXTENSIONS / "CFI"),
    (bedrock.fp.declaration.module.ModuleDeclaration, EXTENSIONS / "FP"),
    (bedrock.fptransa.declaration.module.ModuleDeclaration, EXTENSIONS / "FPTRANSA"),
    (bedrock.vector.declaration.module.ModuleDeclaration, EXTENSIONS / "VECTOR"),
    (bedrock.vectorfp.declaration.module.ModuleDeclaration, EXTENSIONS / "VECTORFP"),
    (bedrock.isa.declaration.module.extension.ExtensionModuleDeclaration, EXTENSIONS / "WAIT"),
    (bedrock.elf.declaration.specification.SpecificationDeclaration, ELF),
    (bedrock.c_abi.declaration.specification.SpecificationDeclaration, C_ABI),
]


def test_the_starting_points_read_every_file() -> None:
    paths: Counter[Path] = Counter()
    for declaration, directory in STARTING_POINTS:
        with pytest.MonkeyPatch.context() as monkeypatch:
            paths += files_read(monkeypatch, declaration, directory)
    # Every module and ABI keeps its engine in `engine/` of its directory, as `extension_files` takes it.
    engines = [directory / "engine" for _, directory in STARTING_POINTS]
    every = [
        path
        for directory in (ISA, ELF, C_ABI)
        for path in directory.rglob("*.yaml")
        if not any(engine in path.parents for engine in engines)
    ]
    assert len(every) == 877
    assert paths == Counter(every)


def _files(declaration: DirectoryDeclaration, directory: Path) -> Iterator[tuple[DirectoryDeclaration, Path]]:
    # Each declaration read from a file below `declaration`, at its directory, `declaration` first.
    yield declaration, directory
    children: list[tuple[object, Path]] = [
        (getattr(declaration, name), directory / mark.directory)
        for name, field in type(declaration).model_fields.items()
        for mark in field.metadata
        if isinstance(mark, Child)
    ]
    if isinstance(declaration, GenericItemCollectionDeclaration):
        collection = cast(GenericItemCollectionDeclaration[DirectoryDeclaration], declaration)
        children += [(item, directory / name) for name, item in collection.items.items()]
    for child, place in children:
        if child is not None:
            yield from _files(cast(DirectoryDeclaration, child), place)


def _own_references(value: object, root: bool = True) -> Iterator[SpecificationReferenceDeclaration]:
    # The references in `value`'s own data, not in its children read from other files.
    if isinstance(value, SpecificationReferenceDeclaration):
        yield value
    elif isinstance(value, DirectoryDeclaration) and not root:
        return
    elif isinstance(value, BaseModel):
        for name in type(value).model_fields:
            yield from _own_references(getattr(value, name), False)
    elif isinstance(value, Mapping):
        for key, item in cast(Mapping[object, object], value).items():
            yield from _own_references(key, False)
            yield from _own_references(item, False)
    elif isinstance(value, (list, tuple, set, frozenset)):
        for item in cast(list[object], value):
            yield from _own_references(item, False)


def _tagged(data: object) -> int:
    # The number of `!ref` values in YAML data.
    if isinstance(data, TaggedSpecificationReference):
        return 1
    if isinstance(data, dict):
        mapping = cast(dict[object, object], data)
        return sum(_tagged(key) + _tagged(item) for key, item in mapping.items())
    if isinstance(data, list):
        return sum(_tagged(item) for item in cast(list[object], data))
    return 0


def test_each_file_holds_the_references_written_in_it() -> None:
    total = 0
    for declaration, directory in STARTING_POINTS:
        for read, place in _files(load(declaration, directory), directory):
            held = Counter(id(reference) for reference in read.references)
            assert held == Counter(id(reference) for reference in _own_references(read)), place
            written = 0 if read.FILE is None else _tagged(read_yaml(place / read.FILE))
            assert len(read.references) == written, place
            total += written
    assert total == 4709
