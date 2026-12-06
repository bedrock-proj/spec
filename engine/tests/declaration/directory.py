from pathlib import Path
from typing import Annotated

import pytest

from bedrock.declaration.child import Child
from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.declaration.main import Declaration, load, read_yaml, validate
from bedrock.declaration.reference import SpecificationReferenceDeclaration


class _Pair(Declaration):
    first: SpecificationReferenceDeclaration
    second: SpecificationReferenceDeclaration


class _Leaf(DirectoryDeclaration):
    FILE = "leaf.yaml"

    target: SpecificationReferenceDeclaration


class _File(DirectoryDeclaration):
    FILE = "file.yaml"

    name: str
    pair: _Pair
    leaf: Annotated[_Leaf, Child("leaf")]


class _Pairs(DirectoryDeclaration):
    FILE = None

    pair: _Pair


def _write(directory: Path) -> None:
    (directory / "file.yaml").write_text("name: x\npair:\n  first: !ref isa/a\n  second: !ref elf/b#C\n")
    (directory / "leaf").mkdir()
    (directory / "leaf" / "leaf.yaml").write_text("target: !ref c/abi/d\n")


def _held(declaration: DirectoryDeclaration) -> list[int]:
    return [id(reference) for reference in declaration.references]


def test_a_file_holds_its_references(tmp_path: Path) -> None:
    _write(tmp_path)
    file = load(_File, tmp_path)
    assert _held(file) == [id(file.pair.first), id(file.pair.second)]


def test_a_child_file_holds_its_own_references(tmp_path: Path) -> None:
    _write(tmp_path)
    file = load(_File, tmp_path)
    assert _held(file.leaf) == [id(file.leaf.target)]
    assert id(file.leaf.target) not in _held(file)


def test_validate_at_a_directory_holds_the_references_of_its_data(tmp_path: Path) -> None:
    _write(tmp_path)
    file = validate(_File, read_yaml(tmp_path / "file.yaml"), tmp_path)
    assert _held(file) == [id(file.pair.first), id(file.pair.second)]
    assert _held(file.leaf) == [id(file.leaf.target)]


def test_validate_without_a_directory_holds_none(tmp_path: Path) -> None:
    (tmp_path / "pairs.yaml").write_text("pair:\n  first: !ref isa/a\n  second: !ref isa/b\n")
    assert validate(_Pairs, read_yaml(tmp_path / "pairs.yaml")).references == ()


def test_a_declaration_takes_its_references_once(tmp_path: Path) -> None:
    _write(tmp_path)
    file = load(_File, tmp_path)
    with pytest.raises(ValueError, match="already holds"):
        file.hold([])
    assert _held(file) == [id(file.pair.first), id(file.pair.second)]
