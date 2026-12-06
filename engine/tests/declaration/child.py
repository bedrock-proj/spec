from pathlib import Path
from typing import Annotated

import pytest
from pydantic import ValidationError

from bedrock.declaration.child import Child
from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.declaration.load_error import DeclarationLoadError
from bedrock.declaration.main import load, validate


class _Leaf(DirectoryDeclaration):
    FILE = "leaf.yaml"

    x: int


class _Parent(DirectoryDeclaration):
    FILE = None

    leaf: Annotated[_Leaf, Child("a")]


class _OptionalParent(DirectoryDeclaration):
    FILE = None

    leaf: Annotated[_Leaf | None, Child("a", optional=True)]


class _FiledParent(DirectoryDeclaration):
    FILE = "parent.yaml"

    leaf: Annotated[_Leaf, Child("a")]


class _Middle(DirectoryDeclaration):
    FILE = "middle.yaml"

    y: int
    leaf: Annotated[_Leaf, Child("c")]


class _Tree(DirectoryDeclaration):
    FILE = None

    first: Annotated[_Leaf, Child("a")]
    second: Annotated[_Middle, Child("b")]


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def _notes(caught: DeclarationLoadError) -> list[str]:
    return [note for error in caught.exceptions for note in error.__notes__]


def test_reads_a_required_child(tmp_path: Path) -> None:
    _write(tmp_path / "a/leaf.yaml", "x: 1\n")
    assert load(_Parent, tmp_path).leaf.x == 1


def test_an_absent_optional_child_is_none(tmp_path: Path) -> None:
    assert load(_OptionalParent, tmp_path).leaf is None


def test_an_absent_required_child_is_an_error_naming_its_path(tmp_path: Path) -> None:
    with pytest.raises(DeclarationLoadError) as caught:
        load(_Parent, tmp_path)
    (error,) = caught.value.exceptions
    assert "a/leaf.yaml" in f"{error} {error.__notes__}"


def test_a_broken_optional_child_is_reported(tmp_path: Path) -> None:
    _write(tmp_path / "a/leaf.yaml", "x: one\n")
    with pytest.raises(DeclarationLoadError) as caught:
        load(_OptionalParent, tmp_path)
    assert _notes(caught.value) == [str(tmp_path / "a/leaf.yaml")]


def test_rejects_a_child_written_as_a_yaml_key(tmp_path: Path) -> None:
    _write(tmp_path / "parent.yaml", "leaf: {x: 1}\n")
    _write(tmp_path / "a/leaf.yaml", "x: 1\n")
    with pytest.raises(DeclarationLoadError) as caught:
        load(_FiledParent, tmp_path)
    assert _notes(caught.value) == [str(tmp_path / "parent.yaml")]


def test_reports_every_broken_file(tmp_path: Path) -> None:
    _write(tmp_path / "a/leaf.yaml", "x: one\n")
    _write(tmp_path / "b/middle.yaml", "y: 2\n")
    _write(tmp_path / "b/c/leaf.yaml", "x: two\n")
    with pytest.raises(DeclarationLoadError) as caught:
        load(_Tree, tmp_path)
    assert all(isinstance(error, ValidationError) for error in caught.value.exceptions)
    assert _notes(caught.value) == [str(tmp_path / "a/leaf.yaml"), str(tmp_path / "b/c/leaf.yaml")]


def test_reports_a_file_that_is_not_yaml(tmp_path: Path) -> None:
    _write(tmp_path / "a/leaf.yaml", "x: [1\n")
    _write(tmp_path / "b/middle.yaml", "y: 2\n")
    _write(tmp_path / "b/c/leaf.yaml", "x: two\n")
    with pytest.raises(DeclarationLoadError) as caught:
        load(_Tree, tmp_path)
    assert _notes(caught.value) == [str(tmp_path / "a/leaf.yaml"), str(tmp_path / "b/c/leaf.yaml")]


def test_a_child_without_a_directory_is_an_error() -> None:
    with pytest.raises(ValidationError, match="no directory to read children from"):
        validate(_Parent, {})


def test_validate_reads_children_from_its_directory(tmp_path: Path) -> None:
    _write(tmp_path / "c/leaf.yaml", "x: 1\n")
    assert validate(_Middle, {"y": 2}, tmp_path).leaf.x == 1


def test_validate_reports_a_broken_child_with_its_own_errors(tmp_path: Path) -> None:
    _write(tmp_path / "c/leaf.yaml", "x: one\n")
    with pytest.raises(DeclarationLoadError) as caught:
        validate(_Middle, {"y": "two"}, tmp_path)
    assert _notes(caught.value) == [str(tmp_path / "c/leaf.yaml"), str(tmp_path)]
    # The parent's error keeps its own line, without the one its failed child put in its field.
    _, own = caught.value.exceptions
    assert isinstance(own, ValidationError)
    assert [line["loc"] for line in own.errors()] == [("y",)]


def test_validate_raises_its_own_error_when_every_child_reads(tmp_path: Path) -> None:
    _write(tmp_path / "c/leaf.yaml", "x: 1\n")
    with pytest.raises(ValidationError):
        validate(_Middle, {"y": "two"}, tmp_path)
